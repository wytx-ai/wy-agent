import os
import json
import logging
import asyncio
import multiprocessing
import signal
import threading
from fastapi import FastAPI, HTTPException, Depends, Request, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Dict, List, Optional
from pydantic import BaseModel
import jwt
from datetime import datetime, timedelta
import hashlib
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# 导入配置和数据库管理器
from settings import BackendSettings as Config
from db_schema import init_database
from database_manager import DatabaseManager
import httpx

# 初始化
if Config.AUTO_MIGRATE:
    init_database(Config.DB_CONFIG)
app = FastAPI(title="WY-Agent API")
db_manager = DatabaseManager(Config.DB_CONFIG)
security = HTTPBearer()


async def _clear_agent_sessions_for_profile(profile_id: int):
    """清除某个智能体配置关联的所有 agent_sessions 状态（智能体更新/删除时调用）"""
    try:
        conversation_ids = db_manager.get_conversation_ids_by_agent_profile(profile_id)
        if not conversation_ids:
            return
        session_ids = [str(cid) for cid in conversation_ids]
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{Config.AGENT_SERVICE_URL}/agent/clear-state-batch",
                json={"session_ids": session_ids}
            )
            if resp.status_code == 200:
                data = resp.json()
                print(f"已清除智能体(profile_id={profile_id})关联的 {data.get('deleted', 0)} 条会话状态")
            else:
                print(f"清除智能体会话状态失败: {resp.text}")
    except Exception as e:
        print(f"调用 Agent Server 清除会话状态失败: {e}")

# Pydantic模型定义（已移除SetCurrentPromptRequest，直接使用Request处理）

# 挂载静态文件 - 使用当前目录
# app.mount("/wy-agent/static", StaticFiles(directory="."), name="static")

# CORS设置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def create_token(user_id: int) -> str:
    """创建JWT token"""
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(days=Config.JWT_EXPIRE_DAYS)
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm=Config.JWT_ALGORITHM)

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> int:
    """验证JWT token"""
    try:
        payload = jwt.decode(credentials.credentials, Config.JWT_SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
        return payload["user_id"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.post("/auth/login")
async def login(username: str = Form(...), password: str = Form(...)):
    """用户登录"""
    user_id = db_manager.authenticate_user(username, password)
    if user_id:
        # 获取用户完整信息
        user_info = db_manager.get_user_by_id(user_id)
        token = create_token(user_id)
        return {
            "token": token, 
            "user_id": user_id, 
            "username": username, 
            "role": user_info.get('role', 'user') if user_info else 'user',
            "message": "登录成功"
        }
    else:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

@app.post("/conversations")
async def create_conversation(request: Request, user_id: int = Depends(verify_token)):
    """创建新会话，可指定智能体配置"""
    # 支持 FormData 和 JSON 两种格式
    content_type = request.headers.get('content-type', '')
    if 'application/json' in content_type:
        body = await request.json()
        title = body.get('title', '新对话')
        agent_profile_id = body.get('agent_profile_id')
    else:
        form = await request.form()
        title = form.get('title', '新对话')
        agent_profile_id = form.get('agent_profile_id')
        if agent_profile_id:
            agent_profile_id = int(agent_profile_id)

    # 如果没指定智能体，使用默认的
    if not agent_profile_id:
        default_profile = db_manager.get_default_agent_profile()
        if default_profile:
            agent_profile_id = default_profile['id']

    # 必须绑定智能体才能创建对话
    if not agent_profile_id:
        raise HTTPException(status_code=400, detail="请先配置智能体后再创建对话")

    # 权限校验：非管理员用户需要检查是否有权使用该智能体
    user_info = db_manager.get_user_by_id(user_id)
    is_admin = user_info and user_info.get('role') == 'admin'
    if not is_admin:
        permitted = db_manager.get_user_permitted_agent_profiles(user_id)
        permitted_ids = [p['id'] for p in permitted]
        if agent_profile_id not in permitted_ids:
            raise HTTPException(status_code=403, detail="您没有权限使用该智能体")

    conversation_id = db_manager.create_conversation(user_id, title, agent_profile_id)
    if conversation_id:
        return {"conversation_id": conversation_id, "message": "会话创建成功", "agent_profile_id": agent_profile_id}
    else:
        raise HTTPException(status_code=500, detail="创建会话失败")

@app.get("/conversations")
async def get_conversations(user_id: int = Depends(verify_token)):
    """获取用户的所有会话"""
    conversations = db_manager.get_user_conversations(user_id)
    return {"conversations": conversations}

@app.post("/conversations/search")
async def search_conversations(request: Request, user_id: int = Depends(verify_token)):
    """
    搜索用户的会话（根据用户提问内容）
    只搜索用户自己的提问，不搜索AI回答
    
    请求体:
        {
            "query": "搜索关键词"
        }
    
    返回:
        {
            "conversations": [
                {
                    "id": 会话ID,
                    "title": "会话标题",
                    "created_at": "创建时间",
                    "matched_message": "匹配的消息片段"
                }
            ]
        }
    """
    try:
        body = await request.json()
        query = body.get('query', '').strip()
        
        if not query:
            return {"conversations": []}
        
        # 调用数据库管理器的搜索方法
        results = db_manager.search_user_conversations(user_id, query)
        
        return {"conversations": results}
    except Exception as e:
        logging.error(f"搜索会话失败: {e}")
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")

@app.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: int, user_id: int = Depends(verify_token)):
    """软删除会话"""
    try:
        # 检查会话是否属于当前用户
        owner_id = db_manager.get_conversation_owner(conversation_id)
        if not owner_id or owner_id != user_id:
            raise HTTPException(status_code=403, detail="无权限删除此会话")

        # 执行软删除
        success = db_manager.soft_delete_conversation(conversation_id)
        if success:
            return {"message": "会话删除成功"}
        else:
            raise HTTPException(status_code=500, detail="删除会话失败")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除会话失败: {str(e)}")

@app.put("/conversations/{conversation_id}/messages/{message_id}")
async def edit_message(
    conversation_id: int,
    message_id: int,
    request: Request,
    user_id: int = Depends(verify_token)
):
    """
    编辑用户消息

    请求体：
    {
        "content": "新的消息内容"
    }

    返回：
    {
        "message": "消息编辑成功",
        "deleted_count": 3  # 删除的后续消息数
    }
    """
    try:
        # 验证会话所有权
        owner_id = db_manager.get_conversation_owner(conversation_id)
        if not owner_id or owner_id != user_id:
            raise HTTPException(status_code=403, detail="无权限访问此会话")

        # 获取消息信息
        message_info = db_manager.get_message_by_id(message_id)
        if not message_info:
            raise HTTPException(status_code=404, detail="消息不存在")

        # 验证消息属于该会话
        if message_info.get('conversation_id') != conversation_id:
            raise HTTPException(status_code=403, detail="消息不属于此会话")

        # 获取请求体
        body = await request.json()
        new_content = body.get('content', '').strip()

        if not new_content:
            raise HTTPException(status_code=400, detail="消息内容不能为空")

        # 更新消息内容
        success = db_manager.update_user_message(message_id, new_content)
        if not success:
            raise HTTPException(status_code=500, detail="更新消息失败")

        # 删除该消息之后的所有消息
        deleted_count = db_manager.delete_message_and_after(conversation_id, message_id)

        # 调用 Agent Server 清除会话状态
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{Config.AGENT_SERVICE_URL}/agent/clear-state",
                    json={
                        "session_id": str(conversation_id),
                        "user_id": str(user_id)
                    }
                )
                if resp.status_code != 200:
                    print(f"清除 Agent 状态失败: {resp.text}")
        except Exception as e:
            print(f"调用 Agent Server 清除状态失败: {e}")

        return {
            "message": "消息编辑成功",
            "deleted_count": deleted_count
        }
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"编辑消息失败: {str(e)}")
        print(f"错误堆栈:\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"编辑消息失败: {str(e)}")

@app.get("/conversations/{conversation_id}/history")
async def get_conversation_history(conversation_id: int, user_id: int = Depends(verify_token)):
    """获取会话历史"""
    history = db_manager.get_conversation_history_with_ids(conversation_id)
    
    # 直接返回原始消息，让前端自己处理渲染
    display_history = []
    for msg in history:
        display_msg = {
            'id': msg.get('id'),
            'user_message': msg.get('user_message'),
            'assistant_message': msg.get('assistant_message'),  # 直接返回原始内容，不转换
            'created_at': msg.get('created_at')
        }
        
        display_history.append(display_msg)
    
    return {"history": display_history}


@app.get("/admin/active-sessions")
async def get_active_sessions(user_id: int = Depends(verify_token)):
    """获取当前活跃会话数量（管理员功能）

    说明：Agent 已拆分为独立 HTTP 服务，活跃会话统计暂不从后端直接读取。
    """
    # TODO: 如需统计活跃会话，可在 Agent Server 中提供对应接口再进行调用
    return {"active_sessions": None, "message": "Agent 为独立 HTTP 服务，活跃会话统计暂未实现"}

@app.post("/chat/{conversation_id}/stop")
async def stop_chat_generation(conversation_id: int, user_id: int = Depends(verify_token)):
    """停止指定会话的AI生成，转发到 Agent Server 执行 interrupt"""
    conversation_owner = db_manager.get_conversation_owner(conversation_id)
    if not conversation_owner or conversation_owner != user_id:
        raise HTTPException(status_code=403, detail="无权操作此会话")
    try:
        url = f"{Config.AGENT_SERVICE_URL}/agent/stop"
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json={"session_id": str(conversation_id)})
            data = resp.json()
            if data.get("status") == "not_found":
                return {"message": "该会话不存在或已结束", "stopped": False}
            return {"message": "已发送停止请求", "stopped": True}
    except Exception as e:
        return {"message": f"停止请求失败: {str(e)}", "stopped": False}

@app.post("/chat/{conversation_id}")
async def chat(conversation_id: int, request: Request, user_id: int = Depends(verify_token)):
    """聊天接口 - 使用智能体服务的真实流式输出"""
    try:
        # 验证会话所有权 - 确保用户只能访问自己的会话
        conversation_owner = db_manager.get_conversation_owner(conversation_id)
        if not conversation_owner or conversation_owner != user_id:
            raise HTTPException(status_code=403, detail="无权访问此会话")
        
        # 检查用户对话次数限制
        try:
            limits = db_manager.check_user_limits(user_id)
            if limits.get('daily_exceeded', False):
                raise HTTPException(status_code=429, detail=f"今日对话次数已达上限 ({limits.get('daily_count', 0)}/{limits.get('daily_limit', 0)})")
            
            # 限制检查通过后，立即增加使用次数
            db_manager.increment_user_usage(user_id)
        except HTTPException as e:
            # 重新抛出HTTP异常（限制超出）
            raise e
        except Exception as e:
            # 如果检查限制失败，暂时允许继续，但记录错误
            print(f"检查用户限制时出错: {e}")
        
        body = await request.json()
        message = body.get('message', '')
        partial_response = body.get('partial_response')  # 新增：部分响应字段
        is_partial = body.get('is_partial', False)      # 新增：是否部分响应
        
        # 添加调试日志
        print(f"=== 聊天API调试信息 ===")
        # print(f"收到的数据: {body}")
        print(f"message: {message}")
        # print(f"partial_response: {partial_response}")
        print(f"is_partial: {is_partial}")
        
        # 如果是部分响应，直接保存到数据库
        if is_partial and partial_response:
            print(f"=== 处理部分响应 ===")
            print(f"conversation_id: {conversation_id}")
            print(f"message: {message}")
            print(f"partial_response: {partial_response[:100]}...")
            
            message_id = db_manager.save_chat_message(conversation_id, message, partial_response)
            print(f"保存结果: {message_id}")
            
            if message_id:
                print("=== 部分响应保存成功 ===")
                return {"message": "部分响应保存成功", "message_id": message_id}
            else:
                print("=== 部分响应保存失败 ===")
                raise HTTPException(status_code=500, detail="保存部分响应失败")
        
        # 正常的AI生成流程
        if not message:
            raise HTTPException(status_code=400, detail="消息不能为空")
        
        # 获取该对话绑定的智能体配置
        profile = None
        profile_id = db_manager.get_conversation_profile_id(conversation_id)
        if profile_id:
            profile = db_manager.get_agent_profile_by_id(profile_id)

        # 提示词：直接使用智能体配置的 system_prompt
        final_system_message = profile.get("system_prompt") if profile else None

        # Agent Server 用 PgSession 自管历史，只需 user_id/session_id/message/system_message
        # MCP 服务器：只用智能体配置绑定的，没绑就不传
        # 权限过滤：非 admin 用户只能使用已授权的 MCP 服务器
        mcp_servers_payload = []
        restricted_mcp_names = []  # 记录被权限过滤掉的 MCP 名称
        try:
            if profile and profile.get('mcp_servers'):
                user_info = db_manager.get_user_by_id(user_id)
                is_admin = user_info and user_info.get('role') == 'admin'

                if is_admin:
                    # admin 不过滤
                    mcp_servers_payload = [
                        {"name": s["name"], "url": s["url"], "transport": s["transport"],
                         "enabled_tools": s.get("enabled_tools")}
                        for s in profile['mcp_servers']
                    ]
                else:
                    # 普通用户：获取有权限的 MCP ID 集合，做交集过滤
                    permitted_servers = db_manager.get_user_permitted_mcp_servers(user_id)
                    permitted_ids = {s['id'] for s in permitted_servers}
                    for s in profile['mcp_servers']:
                        if s.get('id') in permitted_ids:
                            mcp_servers_payload.append({
                                "name": s["name"], "url": s["url"], "transport": s["transport"],
                                "enabled_tools": s.get("enabled_tools")
                            })
                        else:
                            restricted_mcp_names.append(s["name"])
                    if restricted_mcp_names:
                        print(f"用户 {user_id} 无权使用 MCP: {restricted_mcp_names}，已过滤")
        except Exception as e:
            print(f"获取 MCP 服务器失败: {e}")
            mcp_servers_payload = []

        # 技能：使用智能体配置绑定的技能
        skills_payload = []
        if profile and profile.get('skills'):
            skills_payload = [
                {"name": s["name"], "dir_path": s["dir_path"]}
                for s in profile['skills']
            ]

        payload = {
            "user_id": str(user_id),
            "session_id": str(conversation_id),
            "message": message,
            "system_message": final_system_message,
            "mcp_servers": mcp_servers_payload,
            "skills": skills_payload,
            "agent_config": db_manager.get_agent_config_dict(),
        }
        print(f"===== chat payload =====")
        print(f"  profile_id: {profile_id}, profile: {profile.get('name') if profile else None}")
        print(f"  system_message: {final_system_message[:100] if final_system_message else None}...")
        print(f"  mcp_servers: {mcp_servers_payload}")
        print(f"  skills: {skills_payload}")
        print(f"  agent_config: present")
        print(f"========================")

        async def event_stream():
            """
            调用独立的 Agent Server（HTTP），并将其 SSE 流直接转发给前端。
            同时在结束时，将所有 last: true 的消息累积后写入数据库。
            """
            # 如果有被权限过滤掉的 MCP 服务器，先推一条系统提示
            if restricted_mcp_names:
                names_str = "、".join(restricted_mcp_names)
                notice = {
                    "type": "system_notice",
                    "content": f"您没有以下工具的调用权限：{names_str}，有问题请联系管理员"
                }
                yield f"data: {json.dumps(notice, ensure_ascii=False)}\n\n".encode("utf-8")

            # 累积所有 last: true 的 agent_msg.msg（按 id 去重，保留完整推理链）
            agentscope_msg_map = {}  # Map<msgId, msg>
            try:
                # Agent Server 的端点是 POST /agent/chat，conversation_id 在请求体中
                url = Config.AGENT_SERVICE_CHAT_ENDPOINT
                async with httpx.AsyncClient(timeout=None) as client:
                    async with client.stream("POST", url, json=payload) as resp:
                        async for line in resp.aiter_lines():
                            if not line:
                                continue
                            # 原样转发给前端（保持 SSE 协议）
                            yield (line + "\n").encode("utf-8")

                            # 解析 agent_msg，累积所有 last: true 的 msg（完整推理链：多轮助手+工具结果）
                            if line.startswith("data:"):
                                try:
                                    data_str = line[len("data:") :].strip()
                                    if data_str == "[DONE]":
                                        continue
                                    data_obj = json.loads(data_str)
                                    if (
                                        isinstance(data_obj, dict)
                                        and data_obj.get("type") == "agent_msg"
                                        and data_obj.get("last") is True
                                    ):
                                        msg = data_obj.get("msg", {})
                                        if isinstance(msg, dict) and msg.get("id"):
                                            agentscope_msg_map[msg["id"]] = msg
                                except Exception:
                                    pass
            except Exception as e:
                print(f"调用 Agent Server 失败: {e}")
                error_data = {
                    "type": "error",
                    "message": f"Agent 服务调用失败: {str(e)}",
                }
                yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n".encode(
                    "utf-8"
                )
            else:
                # 流结束后，将所有累积的 msg 写入数据库（完整推理链，与 assistant_content 格式一致）
                saved_message_id = None
                if agentscope_msg_map:
                    try:
                        completed_messages = list(agentscope_msg_map.values())
                        if completed_messages:
                            # 将消息数组序列化为 JSON 字符串保存
                            assistant_for_db = json.dumps(
                                completed_messages, ensure_ascii=False
                            )
                            saved_message_id = db_manager.save_chat_message(
                                conversation_id, message, assistant_for_db
                            )
                    except Exception as e:
                        print(f"保存聊天记录失败: {e}")

            # 结束标记（保持原有协议），并把 message_id 传给前端用于立即挂载点赞/点踩按钮
            done_data = {"type": "done"}
            if "saved_message_id" in locals() and saved_message_id:
                done_data["message_id"] = saved_message_id
            yield f"data: {json.dumps(done_data, ensure_ascii=False)}\n\n".encode(
                "utf-8"
            )

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
            },
        )
        
    except HTTPException:
        # 重新抛出HTTP异常（如429限制错误），不包装成500错误
        raise
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"聊天接口异常: {str(e)}")
        print(f"错误堆栈:\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"聊天失败: {str(e)}")

# 前端页面由nginx直接提供，FastAPI只处理API请求

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "database_ready": True,
        "agent_server_url": Config.AGENT_SERVICE_URL,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/platform-config", summary="获取平台公开配置", tags=["公开"])
async def get_platform_config():
    """获取平台名称等公开配置（无需登录）"""
    cfg = db_manager.get_agent_config_dict()
    return {
        "platform_name": cfg.get("platform_name", os.getenv("PLATFORM_NAME", "WY-Agent")),
    }

@app.put("/conversations/{conversation_id}")
async def update_conversation(conversation_id: int, request: Request, user_id: int = Depends(verify_token)):
    """更新会话信息"""
    try:
        body = await request.json()
        title = body.get('title')
        
        if not title:
            raise HTTPException(status_code=400, detail="标题不能为空")
        
        success = db_manager.update_conversation_title(conversation_id, title)
        if success:
            return {"message": "会话标题更新成功"}
        else:
            raise HTTPException(status_code=500, detail="更新会话标题失败")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新会话失败: {str(e)}")

# 用户管理相关API
@app.get("/admin/users")
async def get_all_users(user_id: int = Depends(verify_token)):
    """获取所有用户列表（含用户组信息）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        users = db_manager.get_all_users_with_groups()
        return {"users": users}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户列表失败: {str(e)}")

@app.post("/admin/users")
async def create_user(request: Request, user_id: int = Depends(verify_token)):
    """创建新用户（管理员功能，JSON body）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        body = await request.json()
        username = body.get('username')
        password = body.get('password')
        full_name = body.get('full_name', '')
        role = body.get('role', 'user')
        daily_chat_limit = body.get('daily_chat_limit', 50)
        is_active = body.get('is_active', True)
        group_id = body.get('group_id')

        if not username or not password:
            raise HTTPException(status_code=400, detail="用户名和密码不能为空")
        if role not in ['user', 'admin']:
            raise HTTPException(status_code=400, detail="角色必须是user或admin")
        if daily_chat_limit < 0:
            raise HTTPException(status_code=400, detail="聊天限制不能为负数")

        result = db_manager.create_user_full(
            username=username, password=password, full_name=full_name,
            role=role, daily_chat_limit=daily_chat_limit,
            is_active=is_active, group_id=group_id
        )
        if not result:
            raise HTTPException(status_code=400, detail="用户名已存在")
        return {"message": "用户创建成功", "user": result}
    except HTTPException:
        raise
    except Exception as e:
        print(f"创建用户失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建用户失败: {str(e)}")

@app.put("/admin/users/{target_user_id}/limits")
async def update_user_limits(
    target_user_id: int, 
    request: Request,
    user_id: int = Depends(verify_token)
):
    """更新用户对话次数限制（管理员功能）"""
    # 检查用户是否为管理员
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")
    
    try:
        body = await request.json()
        daily_limit = body.get('daily_limit')
        
        if daily_limit is None:
            raise HTTPException(status_code=400, detail="缺少必要参数")
        
        success = db_manager.update_user_limits(target_user_id, daily_limit)
        if success:
            return {"message": "用户限制更新成功"}
        else:
            raise HTTPException(status_code=500, detail="更新失败")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"参数错误: {str(e)}")

@app.delete("/admin/users/{target_user_id}")
async def delete_user(target_user_id: int, user_id: int = Depends(verify_token)):
    """删除用户（管理员功能）"""
    # 检查用户是否为管理员
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")
    
    try:
        with db_manager.get_connection() as conn:
            with conn.cursor() as cursor:
                # 检查用户是否存在
                cursor.execute("SELECT id, username FROM users WHERE id = %s", (target_user_id,))
                user = cursor.fetchone()
                if not user:
                    raise HTTPException(status_code=404, detail="用户不存在")
                
                # 不能删除自己
                if target_user_id == user_id:
                    raise HTTPException(status_code=400, detail="不能删除自己的账户")
                
                # 删除用户（会级联删除相关数据）
                cursor.execute("DELETE FROM users WHERE id = %s", (target_user_id,))
                conn.commit()
                
                return {
                    "message": f"用户 {user[1]} 已删除"
                }
    except HTTPException:
        raise
    except Exception as e:
        print(f"删除用户失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除用户失败: {str(e)}")

@app.put("/admin/users/{target_user_id}")
async def update_user(target_user_id: int, request: Request, user_id: int = Depends(verify_token)):
    """更新用户信息（管理员功能）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        body = await request.json()
        allowed = {'full_name', 'role', 'daily_chat_limit', 'is_active', 'group_id'}
        updates = {k: v for k, v in body.items() if k in allowed}
        if not updates:
            raise HTTPException(status_code=400, detail="没有可更新的字段")
        result = db_manager.update_user_full(target_user_id, **updates)
        if result:
            return {"message": "用户信息更新成功", "user": result}
        raise HTTPException(status_code=404, detail="用户不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新用户失败: {str(e)}")

@app.put("/admin/users/{target_user_id}/active")
async def toggle_user_active(target_user_id: int, request: Request, user_id: int = Depends(verify_token)):
    """切换用户启用/禁用状态"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        body = await request.json()
        is_active = body.get('is_active')
        if is_active is None:
            raise HTTPException(status_code=400, detail="缺少 is_active 参数")
        if target_user_id == user_id:
            raise HTTPException(status_code=400, detail="不能禁用自己的账户")
        success = db_manager.toggle_user_active(target_user_id, is_active)
        if success:
            return {"message": f"用户已{'启用' if is_active else '禁用'}"}
        raise HTTPException(status_code=404, detail="用户不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"切换用户状态失败: {str(e)}")

@app.put("/admin/users/{target_user_id}/password")
async def reset_user_password(target_user_id: int, request: Request, user_id: int = Depends(verify_token)):
    """重置用户密码"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        body = await request.json()
        new_password = body.get('new_password')
        if not new_password:
            raise HTTPException(status_code=400, detail="新密码不能为空")
        success = db_manager.reset_user_password(target_user_id, new_password)
        if success:
            return {"message": "密码重置成功"}
        raise HTTPException(status_code=404, detail="用户不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"重置密码失败: {str(e)}")

# ========== 用户 MCP 权限管理端点 ==========

@app.get("/admin/users/{target_user_id}/mcp-permissions", summary="获取用户MCP权限", tags=["用户管理"])
async def get_user_mcp_permissions(target_user_id: int, user_id: int = Depends(verify_token)):
    """获取指定用户已分配的 MCP 服务器 ID 列表（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    mcp_server_ids = db_manager.get_user_mcp_server_ids(target_user_id)
    return {"mcp_server_ids": mcp_server_ids}

@app.put("/admin/users/{target_user_id}/mcp-permissions", summary="设置用户MCP权限", tags=["用户管理"])
async def set_user_mcp_permissions(target_user_id: int, request: Request, user_id: int = Depends(verify_token)):
    """全量设置指定用户的 MCP 服务器权限（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        body = await request.json()
        mcp_server_ids = body.get('mcp_server_ids', [])
        success = db_manager.set_user_mcp_permissions(target_user_id, mcp_server_ids)
        if success:
            return {"message": "用户 MCP 权限更新成功"}
        raise HTTPException(status_code=500, detail="更新用户 MCP 权限失败")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设置用户 MCP 权限失败: {str(e)}")

# ========== 用户组管理端点 ==========

@app.get("/admin/user-groups")
async def get_all_user_groups(user_id: int = Depends(verify_token)):
    """获取所有用户组（含成员数）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        groups = db_manager.get_all_user_groups()
        return {"groups": groups}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户组列表失败: {str(e)}")

@app.post("/admin/user-groups")
async def create_user_group(request: Request, user_id: int = Depends(verify_token)):
    """创建用户组"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        body = await request.json()
        name = body.get('name')
        description = body.get('description', '')
        daily_chat_limit = body.get('daily_chat_limit', 50)
        user_ids = body.get('user_ids', [])
        if not name:
            raise HTTPException(status_code=400, detail="用户组名称不能为空")
        result = db_manager.create_user_group(name, description, daily_chat_limit)
        if not result:
            raise HTTPException(status_code=400, detail="用户组名称已存在")
        # 分配成员
        if user_ids:
            db_manager.assign_users_to_group(result['id'], user_ids)
        return {"message": "用户组创建成功", "group": result}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建用户组失败: {str(e)}")

@app.put("/admin/user-groups/{group_id}")
async def update_user_group(group_id: int, request: Request, user_id: int = Depends(verify_token)):
    """更新用户组"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        body = await request.json()
        user_ids = body.get('user_ids')
        allowed = {'name', 'description', 'daily_chat_limit', 'is_active'}
        updates = {k: v for k, v in body.items() if k in allowed}
        if not updates and user_ids is None:
            raise HTTPException(status_code=400, detail="没有可更新的字段")
        if updates:
            result = db_manager.update_user_group(group_id, **updates)
            if not result:
                raise HTTPException(status_code=404, detail="用户组不存在")
        # 更新成员
        if user_ids is not None:
            db_manager.assign_users_to_group(group_id, user_ids)
        return {"message": "用户组更新成功"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新用户组失败: {str(e)}")

@app.get("/admin/user-groups/{group_id}/members")
async def get_user_group_members(group_id: int, user_id: int = Depends(verify_token)):
    """获取用户组的成员ID列表"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    member_ids = db_manager.get_group_member_ids(group_id)
    return {"member_ids": member_ids}

@app.delete("/admin/user-groups/{group_id}")
async def delete_user_group(group_id: int, user_id: int = Depends(verify_token)):
    """删除用户组（有成员时拒绝）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        result = db_manager.delete_user_group(group_id)
        if result.get('success'):
            return {"message": result['message']}
        raise HTTPException(status_code=400, detail=result.get('message', '删除失败'))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除用户组失败: {str(e)}")

@app.get("/admin/users/{target_user_id}/usage")
async def get_user_usage(
    target_user_id: int,
    user_id: int = Depends(verify_token)
):
    """获取用户使用统计（管理员功能）"""
    # 检查用户是否为管理员
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")
    
    usage_info = db_manager.check_user_limits(target_user_id)
    return {"usage": usage_info}


@app.get("/admin/users/{target_user_id}/conversations")
async def get_user_conversations_for_admin(
    target_user_id: int,
    user_id: int = Depends(verify_token)
):
    """
    获取指定用户的会话列表（管理员只读审计）

    说明：
    - 仅管理员可访问
    - 返回目标用户的会话列表（排除已删除的）
    """
    # 检查用户是否为管理员
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    conversations = db_manager.get_user_conversations(target_user_id)
    # RealDictCursor 返回的行可能是 dict-like，这里统一转成 dict，便于 JSON 序列化
    return {"conversations": [dict(c) for c in conversations] if conversations else []}

@app.get("/user/usage")
async def get_my_usage(user_id: int = Depends(verify_token)):
    """获取当前用户的使用统计"""
    usage_info = db_manager.check_user_limits(user_id)
    return {"usage": usage_info}

@app.post("/conversations/{conversation_id}/messages/{message_id}/feedback")
async def submit_message_feedback(
    conversation_id: int,
    message_id: int,
    request: Request,
    user_id: int = Depends(verify_token)
):
    """提交消息反馈（点赞/点踩）"""
    try:
        body = await request.json()
        feedback_type = body.get('feedback_type')  # 1=点赞, -1=点踩
        feedback_text = body.get('feedback_text')  # 点踩时的问题描述
        
        if feedback_type not in [1, -1]:
            raise HTTPException(status_code=400, detail="反馈类型必须是1（点赞）或-1（点踩）")
        
        success = db_manager.save_message_feedback(
            message_id=message_id,
            conversation_id=conversation_id,
            user_id=user_id,
            feedback_type=feedback_type,
            feedback_text=feedback_text
        )
        
        if success:
            return {"message": "反馈提交成功"}
        else:
            raise HTTPException(status_code=500, detail="反馈提交失败")
    except HTTPException:
        raise
    except Exception as e:
        print(f"提交反馈失败: {e}")
        raise HTTPException(status_code=500, detail=f"提交反馈失败: {str(e)}")

@app.get("/conversations/{conversation_id}/messages/{message_id}/feedback")
async def get_message_feedback(
    conversation_id: int,
    message_id: int,
    user_id: int = Depends(verify_token)
):
    """获取消息的反馈状态"""
    try:
        feedback = db_manager.get_message_feedback(message_id, user_id)
        
        if feedback:
            return {
                "has_feedback": True,
                "feedback": feedback
            }
        else:
            return {
                "has_feedback": False,
                "feedback": None
            }
    except Exception as e:
        print(f"获取反馈失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取反馈失败: {str(e)}")


@app.get("/admin/conversations/{conversation_id}/messages/{message_id}/feedback")
async def get_message_feedback_admin(
    conversation_id: int,
    message_id: int,
    user_id: int = Depends(verify_token)
):
    """
    管理员查看消息的所有反馈（用于会话审计页）
    """
    # 检查用户是否为管理员
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    try:
        feedback_list = db_manager.get_message_feedback_all(message_id)
        
        if feedback_list:
            return {
                "has_feedback": True,
                "feedbacks": feedback_list
            }
        else:
            return {
                "has_feedback": False,
                "feedbacks": []
            }
    except Exception as e:
        print(f"获取消息所有反馈失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取消息所有反馈失败: {str(e)}")


# ========== 智能体配置管理 API ==========

# ── 管理员接口 ──

@app.get("/admin/agent-profiles", summary="获取所有智能体配置", tags=["智能体管理"])
async def admin_get_agent_profiles(user_id: int = Depends(verify_token)):
    """获取所有智能体配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    profiles = db_manager.get_all_agent_profiles()
    # 补充创建者信息（is_system / creator_name）
    for p in profiles:
        if p.get('created_by'):
            creator = db_manager.get_user_by_id(p['created_by'])
            if creator and creator.get('role') == 'admin':
                p['is_system'] = True
                p['creator_name'] = ''
            else:
                p['is_system'] = False
                p['creator_name'] = creator.get('full_name', creator.get('username', '')) if creator else ''
        else:
            p['is_system'] = True
            p['creator_name'] = ''
    return {"profiles": profiles}


@app.post("/admin/agent-profiles", summary="创建智能体配置", tags=["智能体管理"])
async def admin_create_agent_profile(request: Request, user_id: int = Depends(verify_token)):
    """创建智能体配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    name = body.get('name')
    description = body.get('description', '')
    icon = body.get('icon', '🤖')
    system_prompt = body.get('system_prompt')
    mcp_server_ids = body.get('mcp_servers', [])
    skill_ids = body.get('skill_ids', [])

    if not name:
        raise HTTPException(status_code=400, detail="智能体名称不能为空")

    profile = db_manager.create_agent_profile(name, description, icon, system_prompt, mcp_server_ids, skill_ids, user_id)
    if profile:
        # 如果创建时指定了权限，立即设置
        permitted_user_ids = body.get('permitted_user_ids')
        permitted_group_ids = body.get('permitted_group_ids')
        if permitted_user_ids is not None or permitted_group_ids is not None:
            db_manager.set_agent_profile_permissions(
                profile['id'],
                permitted_user_ids or [],
                permitted_group_ids or []
            )
        return {"message": "智能体配置创建成功", "profile": profile}
    else:
        raise HTTPException(status_code=500, detail="创建智能体配置失败")


@app.put("/admin/agent-profiles/{profile_id}", summary="更新智能体配置", tags=["智能体管理"])
async def admin_update_agent_profile(profile_id: int, request: Request, user_id: int = Depends(verify_token)):
    """更新智能体配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    # 提取权限字段（不传入 update_agent_profile）
    permitted_user_ids = body.pop('permitted_user_ids', None)
    permitted_group_ids = body.pop('permitted_group_ids', None)

    profile = db_manager.update_agent_profile(profile_id, **body)
    if profile:
        # 如果更新时指定了权限，同步设置
        if permitted_user_ids is not None or permitted_group_ids is not None:
            db_manager.set_agent_profile_permissions(
                profile_id,
                permitted_user_ids or [],
                permitted_group_ids or []
            )
        await _clear_agent_sessions_for_profile(profile_id)
        return {"message": "智能体配置更新成功", "profile": profile}
    else:
        raise HTTPException(status_code=404, detail="智能体配置不存在或更新失败")


@app.delete("/admin/agent-profiles/{profile_id}", summary="删除智能体配置", tags=["智能体管理"])
async def admin_delete_agent_profile(profile_id: int, user_id: int = Depends(verify_token)):
    """删除智能体配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    success = db_manager.delete_agent_profile(profile_id)
    if success:
        await _clear_agent_sessions_for_profile(profile_id)
        return {"message": "智能体配置已删除"}
    else:
        raise HTTPException(status_code=404, detail="智能体配置不存在或删除失败")


@app.put("/admin/agent-profiles/{profile_id}/active", summary="切换智能体启用状态", tags=["智能体管理"])
async def admin_toggle_agent_profile_active(profile_id: int, request: Request, user_id: int = Depends(verify_token)):
    """切换智能体配置的启用/停用状态（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    is_active = body.get('is_active')
    if is_active is None:
        raise HTTPException(status_code=400, detail="is_active参数不能为空")

    success = db_manager.toggle_agent_profile_active(profile_id, is_active)
    if success:
        return {"message": f"智能体已{'启用' if is_active else '停用'}"}
    else:
        raise HTTPException(status_code=404, detail="智能体配置不存在或操作失败")


@app.get("/admin/agent-profiles/{profile_id}/permissions", summary="获取智能体权限", tags=["智能体管理"])
async def admin_get_agent_profile_permissions(profile_id: int, user_id: int = Depends(verify_token)):
    """获取智能体的用户+用户组权限（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    permissions = db_manager.get_agent_profile_permissions(profile_id)
    return permissions


@app.put("/admin/agent-profiles/{profile_id}/permissions", summary="设置智能体权限", tags=["智能体管理"])
async def admin_set_agent_profile_permissions(profile_id: int, request: Request, user_id: int = Depends(verify_token)):
    """设置智能体的用户+用户组权限（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    user_ids = body.get('user_ids', [])
    group_ids = body.get('group_ids', [])

    success = db_manager.set_agent_profile_permissions(profile_id, user_ids, group_ids)
    if success:
        return {"message": "智能体权限设置成功"}
    else:
        raise HTTPException(status_code=500, detail="设置权限失败")


# ── 用户接口 ──

@app.get("/agent-profiles", summary="获取启用的智能体列表", tags=["智能体管理"])
async def get_agent_profiles(user_id: int = Depends(verify_token)):
    """获取用户可用的智能体配置，管理员看全部，普通用户看授权的"""
    user_info = db_manager.get_user_by_id(user_id)
    is_admin = user_info and user_info.get('role') == 'admin'

    if is_admin:
        profiles = db_manager.get_active_agent_profiles()
    else:
        profiles = db_manager.get_user_permitted_agent_profiles(user_id)

    # 补充 mcp_servers、skills 和创建者信息
    for p in profiles:
        # 如果是来自 get_user_permitted_agent_profiles，需要补充关联数据
        if 'mcp_servers' not in p or 'skills' not in p:
            full_profile = db_manager.get_agent_profile_by_id(p['id'])
            if full_profile:
                p['mcp_servers'] = full_profile.get('mcp_servers', [])
                p['skills'] = full_profile.get('skills', [])
        # Add creator info
        if p.get('created_by'):
            creator = db_manager.get_user_by_id(p['created_by'])
            if creator and creator.get('role') == 'admin':
                p['is_system'] = True
                p['creator_name'] = ''
            else:
                p['is_system'] = False
                p['creator_name'] = creator.get('full_name', creator.get('username', '')) if creator else ''
        else:
            p['is_system'] = True
            p['creator_name'] = ''
    return {"profiles": profiles}


@app.get("/agent-profiles/my", summary="获取我的智能体", tags=["智能体管理"])
async def get_my_agent_profiles(user_id: int = Depends(verify_token)):
    """获取当前用户创建的智能体列表"""
    profiles = db_manager.get_user_agent_profiles(user_id)
    return {"profiles": profiles}


@app.post("/agent-profiles", summary="用户创建智能体", tags=["智能体管理"])
async def create_user_agent_profile(request: Request, user_id: int = Depends(verify_token)):
    """用户创建自己的智能体"""
    body = await request.json()
    name = body.get('name')
    description = body.get('description', '')
    icon = body.get('icon', '🤖')
    mcp_server_ids = body.get('mcp_servers')
    system_prompt = body.get('system_prompt')
    skill_ids = body.get('skill_ids')
    status = body.get('status', 'draft')

    if not name:
        raise HTTPException(status_code=400, detail="智能体名称不能为空")

    profile = db_manager.create_user_agent_profile(
        user_id, name, description, icon, mcp_server_ids, system_prompt, skill_ids, status
    )
    if profile:
        return {"message": "智能体创建成功", "profile": profile}
    else:
        raise HTTPException(status_code=500, detail="创建智能体失败")


@app.put("/agent-profiles/my/{profile_id}", summary="用户更新自己的智能体", tags=["智能体管理"])
async def update_my_agent_profile(profile_id: int, request: Request, user_id: int = Depends(verify_token)):
    """用户更新自己创建的智能体"""
    body = await request.json()
    profile = db_manager.update_user_agent_profile(user_id, profile_id, **body)
    if profile:
        await _clear_agent_sessions_for_profile(profile_id)
        return {"message": "智能体更新成功", "profile": profile}
    else:
        raise HTTPException(status_code=404, detail="智能体不存在或无权修改")


@app.delete("/agent-profiles/my/{profile_id}", summary="用户删除自己的智能体", tags=["智能体管理"])
async def delete_my_agent_profile(profile_id: int, user_id: int = Depends(verify_token)):
    """用户删除自己创建的智能体"""
    success = db_manager.delete_user_agent_profile(user_id, profile_id)
    if success:
        await _clear_agent_sessions_for_profile(profile_id)
        return {"message": "智能体已删除"}
    else:
        raise HTTPException(status_code=404, detail="智能体不存在或无权删除")


@app.get("/agent-profiles/my/{profile_id}/permissions", summary="获取自己智能体的权限", tags=["智能体管理"])
async def get_my_agent_profile_permissions(profile_id: int, user_id: int = Depends(verify_token)):
    """用户获取自己创建的智能体的权限设置"""
    profile = db_manager.get_agent_profile_by_id(profile_id)
    if not profile or profile.get('created_by') != user_id:
        raise HTTPException(status_code=404, detail="智能体不存在或无权操作")
    permissions = db_manager.get_agent_profile_permissions(profile_id)
    return permissions


@app.put("/agent-profiles/my/{profile_id}/permissions", summary="设置自己智能体的权限", tags=["智能体管理"])
async def set_my_agent_profile_permissions(profile_id: int, request: Request, user_id: int = Depends(verify_token)):
    """用户设置自己创建的智能体的权限"""
    profile = db_manager.get_agent_profile_by_id(profile_id)
    if not profile or profile.get('created_by') != user_id:
        raise HTTPException(status_code=404, detail="智能体不存在或无权操作")

    body = await request.json()
    user_ids = body.get('user_ids', [])
    group_ids = body.get('group_ids', [])

    success = db_manager.set_agent_profile_permissions(profile_id, user_ids, group_ids)
    if success:
        return {"message": "智能体权限设置成功"}
    else:
        raise HTTPException(status_code=500, detail="设置权限失败")


@app.get("/agent-profiles/{profile_id}", summary="获取单个智能体配置", tags=["智能体管理"])
async def get_agent_profile(profile_id: int, user_id: int = Depends(verify_token)):
    """获取单个智能体配置详情（用于编辑页面）"""
    profile = db_manager.get_agent_profile_by_id(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="智能体不存在")
    return {"profile": profile}


@app.get("/agent-profiles/{profile_id}/mcp-access", summary="检查用户对智能体MCP的访问权限", tags=["智能体管理"])
async def check_agent_profile_mcp_access(profile_id: int, user_id: int = Depends(verify_token)):
    """检查当前用户对指定智能体绑定的 MCP 服务器的访问权限。
    返回可用和受限的 MCP 列表。"""
    profile = db_manager.get_agent_profile_by_id(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="智能体不存在")

    mcp_servers = profile.get('mcp_servers') or []
    if not mcp_servers:
        return {"available": [], "restricted": []}

    user_info = db_manager.get_user_by_id(user_id)
    is_admin = user_info and user_info.get('role') == 'admin'

    if is_admin:
        available = [{"id": s["id"], "name": s["name"]} for s in mcp_servers]
        return {"available": available, "restricted": []}

    permitted_servers = db_manager.get_user_permitted_mcp_servers(user_id)
    permitted_ids = {s['id'] for s in permitted_servers}

    available = []
    restricted = []
    for s in mcp_servers:
        item = {"id": s["id"], "name": s["name"]}
        if s.get('id') in permitted_ids:
            available.append(item)
        else:
            restricted.append(item)

    return {"available": available, "restricted": restricted}


# ========== 测试对话 API（内嵌编辑页） ==========

@app.post("/agent/test-chat", summary="测试对话（不保存）", tags=["智能体管理"])
async def test_chat(request: Request, user_id: int = Depends(verify_token)):
    """
    临时测试对话端点：接收前端当前编辑的配置（而非数据库配置），
    代理到 Agent Server，SSE 流式返回，不创建会话、不保存消息、不计入用量。
    """
    import uuid

    body = await request.json()
    message = body.get('message', '')
    system_message = body.get('system_message')
    mcp_server_ids = body.get('mcp_server_ids', [])
    skill_ids = body.get('skill_ids', [])
    history = body.get('history', [])

    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")

    # 生成临时 session_id
    ephemeral_session_id = f"test-{user_id}-{uuid.uuid4().hex[:8]}"

    # 从 DB 查询 MCP 服务器完整配置
    mcp_servers_payload = []
    for sid in mcp_server_ids:
        server = db_manager.get_mcp_server_by_id(sid)
        if server:
            mcp_servers_payload.append({
                "name": server["name"],
                "url": server["url"],
                "transport": server["transport"],
                "enabled_tools": None
            })

    # 从 DB 查询技能完整配置
    skills_payload = []
    for sid in skill_ids:
        skill = db_manager.get_skill_by_id(sid)
        if skill and skill.get('dir_path'):
            skills_payload.append({
                "name": skill["name"],
                "dir_path": skill["dir_path"]
            })

    # 构建消息列表（历史 + 当前消息）
    messages = []
    for h in history:
        if h.get('role') and h.get('content'):
            messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": message})

    payload = {
        "user_id": str(user_id),
        "session_id": ephemeral_session_id,
        "message": message,
        "system_message": system_message,
        "mcp_servers": mcp_servers_payload,
        "skills": skills_payload,
        "agent_config": db_manager.get_agent_config_dict(),
    }

    print(f"===== test-chat payload =====")
    print(f"  ephemeral_session: {ephemeral_session_id}")
    print(f"  system_message: {system_message[:100] if system_message else None}...")
    print(f"  mcp_servers: {mcp_servers_payload}")
    print(f"  skills: {skills_payload}")
    print(f"  agent_config: present")
    print(f"=============================")

    async def event_stream():
        try:
            url = Config.AGENT_SERVICE_CHAT_ENDPOINT
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream("POST", url, json=payload) as resp:
                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        yield (line + "\n").encode("utf-8")
        except Exception as e:
            print(f"test-chat 调用 Agent Server 失败: {e}")
            error_data = {
                "type": "error",
                "message": f"Agent 服务调用失败: {str(e)}",
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n".encode("utf-8")

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# ========== MCP 服务器管理 API（管理员） ==========

@app.get("/admin/mcp-servers", summary="获取所有MCP服务器", tags=["MCP管理"])
async def admin_get_mcp_servers(user_id: int = Depends(verify_token)):
    """获取所有 MCP 服务器配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    servers = db_manager.get_all_mcp_servers()
    return {"servers": servers}


@app.post("/admin/mcp-servers", summary="创建MCP服务器", tags=["MCP管理"])
async def admin_create_mcp_server(request: Request, user_id: int = Depends(verify_token)):
    """创建 MCP 服务器配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    name = body.get('name')
    url = body.get('url')
    transport = body.get('transport', 'streamable_http')
    description = body.get('description', '')

    if not name or not url:
        raise HTTPException(status_code=400, detail="名称和URL不能为空")

    server = db_manager.create_mcp_server(name, url, transport, description, user_id)
    if server:
        return {"message": "MCP服务器创建成功", "server": server}
    else:
        raise HTTPException(status_code=500, detail="创建MCP服务器失败（名称可能已存在）")


@app.put("/admin/mcp-servers/{server_id}", summary="更新MCP服务器", tags=["MCP管理"])
async def admin_update_mcp_server(server_id: int, request: Request, user_id: int = Depends(verify_token)):
    """更新 MCP 服务器配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    server = db_manager.update_mcp_server(server_id, **body)
    if server:
        return {"message": "MCP服务器更新成功", "server": server}
    else:
        raise HTTPException(status_code=404, detail="MCP服务器不存在或更新失败")


@app.delete("/admin/mcp-servers/{server_id}", summary="删除MCP服务器", tags=["MCP管理"])
async def admin_delete_mcp_server(server_id: int, user_id: int = Depends(verify_token)):
    """删除 MCP 服务器配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    success = db_manager.delete_mcp_server(server_id)
    if success:
        return {"message": "MCP服务器删除成功"}
    else:
        raise HTTPException(status_code=404, detail="MCP服务器不存在或删除失败")


@app.put("/admin/mcp-servers/{server_id}/active", summary="切换MCP服务器启用状态", tags=["MCP管理"])
async def admin_toggle_mcp_server_active(server_id: int, request: Request, user_id: int = Depends(verify_token)):
    """切换 MCP 服务器的启用/停用状态（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    is_active = body.get('is_active')

    if is_active is None:
        raise HTTPException(status_code=400, detail="is_active参数不能为空")

    success = db_manager.toggle_mcp_server_active(server_id, is_active)
    if success:
        return {"message": f"MCP服务器已{'启用' if is_active else '停用'}"}
    else:
        raise HTTPException(status_code=404, detail="MCP服务器不存在或操作失败")


@app.get("/admin/mcp-servers/{server_id}/permissions", summary="获取MCP服务权限", tags=["MCP管理"])
async def admin_get_mcp_server_permissions(server_id: int, user_id: int = Depends(verify_token)):
    """获取 MCP 服务的用户+用户组权限（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    permissions = db_manager.get_mcp_server_permissions(server_id)
    return permissions


@app.put("/admin/mcp-servers/{server_id}/permissions", summary="设置MCP服务权限", tags=["MCP管理"])
async def admin_set_mcp_server_permissions(server_id: int, request: Request, user_id: int = Depends(verify_token)):
    """设置 MCP 服务的用户+用户组权限（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    user_ids = body.get('user_ids', [])
    group_ids = body.get('group_ids', [])

    success = db_manager.set_mcp_server_permissions(server_id, user_ids, group_ids)
    if success:
        return {"message": "MCP服务权限设置成功"}
    else:
        raise HTTPException(status_code=500, detail="设置MCP服务权限失败")


@app.put("/admin/mcp-servers/{server_id}/tool-descriptions", summary="保存MCP工具自定义描述", tags=["MCP管理"])
async def admin_save_tool_descriptions(server_id: int, request: Request, user_id: int = Depends(verify_token)):
    """保存 MCP 服务器的工具自定义描述（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    tool_descriptions = body.get('tool_descriptions', {})

    import json
    success = db_manager.update_tool_descriptions(server_id, json.dumps(tool_descriptions, ensure_ascii=False))
    if success:
        return {"message": "工具描述保存成功"}
    else:
        raise HTTPException(status_code=404, detail="MCP服务器不存在或保存失败")


@app.get("/admin/mcp-servers/{server_id}/tool-descriptions", summary="获取MCP工具自定义描述", tags=["MCP管理"])
async def admin_get_tool_descriptions(server_id: int, user_id: int = Depends(verify_token)):
    """获取 MCP 服务器的工具自定义描述（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    server = db_manager.get_mcp_server_by_id(server_id)
    if not server:
        raise HTTPException(status_code=404, detail="MCP服务器不存在")

    import json
    tool_descriptions = {}
    if server.get('tool_descriptions'):
        try:
            tool_descriptions = json.loads(server['tool_descriptions'])
        except json.JSONDecodeError:
            pass
    return {"tool_descriptions": tool_descriptions}


# ========== MCP 测试 API（代理到 Agent Server） ==========

@app.post("/admin/mcp-servers/test-connection", summary="测试MCP服务器连接", tags=["MCP管理"])
async def admin_test_mcp_connection(request: Request, user_id: int = Depends(verify_token)):
    """测试 MCP 服务器连接（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    url = body.get('url')
    transport = body.get('transport', 'streamable_http')

    if not url:
        raise HTTPException(status_code=400, detail="URL不能为空")

    try:
        agent_url = f"{Config.AGENT_SERVICE_URL}/agent/mcp-test"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(agent_url, json={
                "url": url,
                "transport": transport,
                "action": "connect"
            })
            return resp.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"测试连接失败: {str(e)}")


@app.post("/admin/mcp-servers/list-tools", summary="获取MCP服务器工具列表", tags=["MCP管理"])
async def admin_list_mcp_tools(request: Request, user_id: int = Depends(verify_token)):
    """获取 MCP 服务器的工具列表（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    url = body.get('url')
    transport = body.get('transport', 'streamable_http')

    if not url:
        raise HTTPException(status_code=400, detail="URL不能为空")

    try:
        agent_url = f"{Config.AGENT_SERVICE_URL}/agent/mcp-test"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(agent_url, json={
                "url": url,
                "transport": transport,
                "action": "list_tools"
            })
            return resp.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取工具列表失败: {str(e)}")


@app.post("/admin/mcp-servers/call-tool", summary="调用MCP工具", tags=["MCP管理"])
async def admin_call_mcp_tool(request: Request, user_id: int = Depends(verify_token)):
    """调用 MCP 服务器的指定工具（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    url = body.get('url')
    transport = body.get('transport', 'streamable_http')
    tool_name = body.get('tool_name')
    tool_params = body.get('tool_params', {})

    if not url or not tool_name:
        raise HTTPException(status_code=400, detail="URL和工具名称不能为空")

    try:
        agent_url = f"{Config.AGENT_SERVICE_URL}/agent/mcp-test"
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(agent_url, json={
                "url": url,
                "transport": transport,
                "action": "call_tool",
                "tool_name": tool_name,
                "tool_params": tool_params
            })
            return resp.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"调用工具失败: {str(e)}")


# ========== 技能管理 API（管理员） ==========

@app.get("/admin/skills", summary="获取所有技能", tags=["技能管理"])
async def admin_get_skills(user_id: int = Depends(verify_token)):
    """获取所有技能配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    skills = db_manager.get_all_skills()
    return {"skills": skills}


@app.post("/admin/skills", summary="创建技能", tags=["技能管理"])
async def admin_create_skill(request: Request, user_id: int = Depends(verify_token)):
    """创建技能配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    name = body.get('name')
    content = body.get('content', '')
    description = body.get('description', '')

    if not name:
        raise HTTPException(status_code=400, detail="名称不能为空")

    skill = db_manager.create_skill(name, content, description, user_id)
    if skill:
        return {"message": "技能创建成功", "skill": skill}
    else:
        raise HTTPException(status_code=500, detail="创建技能失败（名称可能已存在）")


@app.put("/admin/skills/{skill_id}", summary="更新技能", tags=["技能管理"])
async def admin_update_skill(skill_id: int, request: Request, user_id: int = Depends(verify_token)):
    """更新技能配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    skill = db_manager.update_skill(skill_id, **body)
    if skill:
        return {"message": "技能更新成功", "skill": skill}
    else:
        raise HTTPException(status_code=404, detail="技能不存在或更新失败")


@app.delete("/admin/skills/{skill_id}", summary="删除技能", tags=["技能管理"])
async def admin_delete_skill(skill_id: int, user_id: int = Depends(verify_token)):
    """删除技能配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    success = db_manager.delete_skill(skill_id)
    if success:
        return {"message": "技能删除成功"}
    else:
        raise HTTPException(status_code=404, detail="技能不存在或删除失败")


@app.put("/admin/skills/{skill_id}/active", summary="切换技能启用状态", tags=["技能管理"])
async def admin_toggle_skill_active(skill_id: int, request: Request, user_id: int = Depends(verify_token)):
    """切换技能的启用/停用状态（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    is_active = body.get('is_active')

    if is_active is None:
        raise HTTPException(status_code=400, detail="is_active参数不能为空")

    success = db_manager.toggle_skill_active(skill_id, is_active)
    if success:
        return {"message": f"技能已{'启用' if is_active else '停用'}"}
    else:
        raise HTTPException(status_code=404, detail="技能不存在或操作失败")


# ========== 公开资源端点（用户可见） ==========

@app.get("/agent-profiles/options/mcp", summary="获取启用的MCP服务器", tags=["公开资源"])
async def get_active_mcp_servers_for_user(user_id: int = Depends(verify_token)):
    """获取用户可用的启用 MCP 服务器（管理员看全部，普通用户按权限过滤）"""
    user_info = db_manager.get_user_by_id(user_id)
    if user_info and user_info.get('role') == 'admin':
        servers = db_manager.get_active_mcp_servers()
    else:
        servers = db_manager.get_user_permitted_mcp_servers(user_id)
    return {"servers": [{"id": s["id"], "name": s["name"], "description": s.get("description", "")} for s in servers]}


@app.get("/agent-profiles/options/skills", summary="获取启用的技能", tags=["公开资源"])
async def get_active_skills_for_user(user_id: int = Depends(verify_token)):
    """获取所有启用的技能（所有已认证用户可用，创建智能体时选择）"""
    skills = db_manager.get_active_skills()
    return {"skills": [{"id": s["id"], "name": s["name"], "description": s.get("description", "")} for s in skills]}


@app.get("/agent-profiles/options/users", summary="获取可分享的用户列表", tags=["公开资源"])
async def get_users_for_sharing(user_id: int = Depends(verify_token)):
    """获取所有活跃用户（供智能体分享时选择，不含敏感字段）"""
    all_users = db_manager.get_all_users_with_groups()
    users = [
        {
            "id": u["id"],
            "username": u["username"],
            "full_name": u.get("full_name", ""),
            "group_id": u.get("group_id"),
            "group_name": u.get("group_name", ""),
        }
        for u in all_users if u.get("is_active", True)
    ]
    groups = db_manager.get_all_user_groups()
    return {"users": users, "groups": groups}


@app.post("/mcp-servers/list-tools", summary="获取MCP服务器工具列表", tags=["公开资源"])
async def list_mcp_tools(request: Request, user_id: int = Depends(verify_token)):
    """通过 server_id 获取 MCP 服务器的工具列表（所有已认证用户可用）"""
    body = await request.json()
    server_id = body.get('server_id')
    if not server_id:
        raise HTTPException(status_code=400, detail="server_id 不能为空")

    server = db_manager.get_mcp_server_by_id(server_id)
    if not server:
        raise HTTPException(status_code=404, detail="MCP 服务器不存在")

    try:
        agent_url = f"{Config.AGENT_SERVICE_URL}/agent/mcp-test"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(agent_url, json={
                "url": server["url"],
                "transport": server.get("transport", "streamable_http"),
                "action": "list_tools"
            })
            result = resp.json()

            # 合并自定义工具描述
            if result.get("status") == "ok" and result.get("tools"):
                import json as _json
                custom_descs = {}
                if server.get("tool_descriptions"):
                    try:
                        custom_descs = _json.loads(server["tool_descriptions"])
                    except _json.JSONDecodeError:
                        pass
                if custom_descs:
                    for tool in result["tools"]:
                        tool_name = tool.get("name")
                        if tool_name and tool_name in custom_descs and custom_descs[tool_name]:
                            tool["description"] = custom_descs[tool_name]

            return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取工具列表失败: {str(e)}")


# 路由已直接挂载到app上


# ========== Agent Server 配置管理 API（管理员） ==========

@app.get("/admin/agent-config", summary="获取所有Agent配置", tags=["Agent配置"])
async def admin_get_agent_config(user_id: int = Depends(verify_token)):
    """获取所有 Agent Server 配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    configs = db_manager.get_all_agent_config()
    return {"configs": configs}


@app.put("/admin/agent-config", summary="批量更新Agent配置", tags=["Agent配置"])
async def admin_update_agent_config_batch(request: Request, user_id: int = Depends(verify_token)):
    """批量更新 Agent Server 配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    updates = body.get('updates', {})
    if not updates:
        raise HTTPException(status_code=400, detail="updates 不能为空")

    success = db_manager.update_agent_configs_batch(updates)
    if success:
        return {"message": "配置更新成功"}
    raise HTTPException(status_code=500, detail="配置更新失败")


@app.put("/admin/agent-config/{key}", summary="更新单个Agent配置", tags=["Agent配置"])
async def admin_update_agent_config(key: str, request: Request, user_id: int = Depends(verify_token)):
    """更新单个 Agent Server 配置（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    body = await request.json()
    value = body.get('value')
    if value is None:
        raise HTTPException(status_code=400, detail="value 不能为空")

    success = db_manager.update_agent_config(key, str(value))
    if success:
        return {"message": "配置更新成功"}
    raise HTTPException(status_code=404, detail="配置项不存在")


@app.post("/admin/agent-config/test-llm", summary="测试 LLM 连接", tags=["Agent配置"])
async def admin_test_llm(request: Request, user_id: int = Depends(verify_token)):
    """测试 LLM 配置是否能正常连通大模型（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")

    # 支持请求体传入临时值（编辑模式下还没保存），也支持不传（用数据库已保存的值）
    body = {}
    try:
        body = await request.json()
    except Exception:
        pass

    # 从数据库读取当前配置
    config_dict = db_manager.get_agent_config_dict()
    model_name = body.get('model_name') or config_dict.get('llm_model_name', '')
    api_base = body.get('api_base') or config_dict.get('llm_api_base', '')
    api_key = body.get('api_key') or config_dict.get('llm_api_key', '')

    if not model_name or not api_base:
        raise HTTPException(status_code=400, detail="模型名称和 API 地址不能为空")

    # 调用 OpenAI-compatible API
    url = f"{api_base.rstrip('/')}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": "你好"}],
        "max_tokens": 10,
        "stream": False,
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
        if resp.status_code == 200:
            data = resp.json()
            return {
                "status": "ok",
                "model": model_name,
                "message": "连接成功，模型响应正常",
            }
        else:
            error_detail = ""
            try:
                err_data = resp.json()
                error_detail = err_data.get("error", {}).get("message", "") or json.dumps(err_data, ensure_ascii=False)
            except Exception:
                error_detail = resp.text[:500]
            return {
                "status": "error",
                "model": model_name,
                "message": f"API 返回错误 (HTTP {resp.status_code}): {error_detail}",
            }
    except httpx.TimeoutException:
        return {
            "status": "error",
            "model": model_name,
            "message": "连接超时，请检查 API 地址是否可达",
        }
    except httpx.ConnectError:
        return {
            "status": "error",
            "model": model_name,
            "message": "无法连接到 API 服务器，请检查 API 地址",
        }
    except Exception as e:
        return {
            "status": "error",
            "model": model_name,
            "message": f"测试失败: {str(e)}",
        }


# ========== 运营监控 API ==========

@app.get("/admin/monitor/overview", summary="运营监控概览", tags=["运营监控"])
async def admin_monitor_overview(user_id: int = Depends(verify_token)):
    """获取运营监控概览数据（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")
    data = db_manager.get_monitor_overview()
    if not data:
        raise HTTPException(status_code=500, detail="获取监控数据失败")
    return data

@app.get("/admin/monitor/conversations", summary="监控对话列表", tags=["运营监控"])
async def admin_monitor_conversations(
    user_id: int = Depends(verify_token),
    filter_user_id: int = None,
    agent_id: int = None,
    date_from: str = None,
    date_to: str = None,
    page: int = 1,
    page_size: int = 20
):
    """获取监控对话列表（分页，管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return db_manager.get_monitor_conversations(
        user_id=filter_user_id, agent_id=agent_id,
        date_from=date_from, date_to=date_to,
        page=page, page_size=page_size
    )

@app.get("/admin/monitor/conversations/{conversation_id}/detail", summary="对话详情", tags=["运营监控"])
async def admin_monitor_conversation_detail(conversation_id: int, user_id: int = Depends(verify_token)):
    """获取单个对话的完整内容（管理员）"""
    user_info = db_manager.get_user_by_id(user_id)
    if not user_info or user_info.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="需要管理员权限")
    detail = db_manager.get_monitor_conversation_detail(conversation_id)
    if not detail:
        raise HTTPException(status_code=404, detail="对话不存在")
    return detail


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=Config.SERVER_HOST, port=Config.SERVER_PORT)
