import sys
import asyncio
import os
from pathlib import Path

# Windows 下 uvicorn 默认用 SelectorEventLoop，不支持 asyncio.create_subprocess_exec()
# 必须在所有 asyncio 代码执行前切换为 ProactorEventLoop，否则工具调用返回 "Error: "
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# 固定 tiktoken 缓存目录到当前目录（agent_server），避免访问外网
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(BASE_DIR))

import json
import time
from typing import Any, AsyncGenerator, Optional

import aiomysql
from agentscope import logger
from agentscope.agent import ReActAgent
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.message import Msg, TextBlock
from agentscope.model import OpenAIChatModel
from agentscope.module import StateModule
from agentscope.session._session_base import SessionBase
from agentscope.token import TokenCounterBase
from agentscope.token import HuggingFaceTokenCounter
from agentscope.tool import Toolkit
from agentscope.mcp import HttpStatefulClient
from agentscope.plan import PlanNotebook
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from settings import AgentSettings as config


# ─── Token 计数器（优先用本地 HuggingFace tokenizer，兜底字符估算） ────────────


def _flatten_content(content: Any) -> str:
    """将消息的 content 展平为纯字符串。

    AgentScope 消息的 content 可能是 str 或 list[TextBlock|ToolUseBlock|...]，
    HuggingFace chat_template 只接受 str，需要在计数前转换。
    """
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                # TextBlock: {"type": "text", "text": "..."}
                if block.get("type") == "text":
                    parts.append(block.get("text", ""))
                # ToolUseBlock: 取 name + input 的文本表示
                elif block.get("type") == "tool_use":
                    parts.append(f"[tool_use: {block.get('name', '')}({json.dumps(block.get('input', {}), ensure_ascii=False)})]")
                # ToolResultBlock: 取 output 文本
                elif block.get("type") == "tool_result":
                    output = block.get("output", [])
                    for item in output:
                        if isinstance(item, dict) and item.get("type") == "text":
                            parts.append(item.get("text", ""))
                else:
                    parts.append(str(block))
            else:
                parts.append(str(block))
        return "\n".join(parts)
    return str(content) if content else ""


class _SafeHuggingFaceCounter(TokenCounterBase):
    """包装 HuggingFaceTokenCounter，将 list content 展平为 str 后再计数。"""

    def __init__(self, inner: HuggingFaceTokenCounter) -> None:
        self._inner = inner

    async def count(self, messages: list[dict], **kwargs) -> int:
        safe_msgs = []
        for msg in messages:
            safe_msg = dict(msg)
            safe_msg["content"] = _flatten_content(msg.get("content", ""))
            safe_msgs.append(safe_msg)
        return await self._inner.count(safe_msgs, **kwargs)


class _CharEstimationCounter(TokenCounterBase):
    """兜底：根据字符数粗略估算 token 数（无外部依赖）。"""

    async def count(self, messages, **kwargs) -> int:
        total_chars = 0
        for msg in messages:
            total_chars += len(_flatten_content(msg.get("content", "")))
        return max(1, total_chars // 2)


def _create_token_counter() -> TokenCounterBase:
    """创建 token 计数器：优先加载本地 DeepSeek tokenizer，失败则降级为字符估算。"""
    tokenizer_path = Path(config.TOKENIZER_PATH)
    if tokenizer_path.exists():
        try:
            inner = HuggingFaceTokenCounter(
                pretrained_model_name_or_path=str(tokenizer_path),
                trust_remote_code=True,
            )
            logger.info("Token counter: HuggingFace tokenizer loaded from %s", tokenizer_path)
            return _SafeHuggingFaceCounter(inner)
        except Exception as e:
            logger.warning("Failed to load HuggingFace tokenizer: %s, falling back to char estimation", e)
    else:
        logger.warning("Tokenizer path %s not found, using char estimation", tokenizer_path)

    return _CharEstimationCounter()


# 全局单例，进程启动时加载一次
_token_counter = _create_token_counter()


# ─── ShortTermMemory ──────────────────────────────────────────────────────────

class ShortTermMemory(InMemoryMemory):
    """短期记忆：InMemoryMemory + OpenAITokenCounter 精确截断 + 轮次限制 + 滚动摘要。

    - 超过 max_tool_message_tokens 的工具结果自动截断，原文落盘
    - 只向 LLM 提交最近 keep_recent_rounds 轮（以用户消息数为基准）对话
    - 被挤出滑动窗口的消息先做 LLM 增量摘要再删除（rolling summary）
    """

    def __init__(
        self,
        model_name: str,
        max_tool_message_tokens: int = 2000,
        keep_recent_rounds: int = 10,
        store_dir: str = "memory_store",
        rolling_summary_enabled: bool = False,
        rolling_summary_max_tokens: int = 2000,
        summary_llm: Optional[OpenAIChatModel] = None,
        summary_formatter: Optional[OpenAIChatFormatter] = None,
    ) -> None:
        """初始化短期记忆。

        @param {str} model_name - 用于 token 计数的模型名（OpenAI 格式）
        @param {int} max_tool_message_tokens - 单条工具消息的 token 上限
        @param {int} keep_recent_rounds - 向 LLM 提交的最近用户对话轮数
        @param {str} store_dir - 超长工具结果落盘目录
        @param {bool} rolling_summary_enabled - 是否启用滚动摘要
        @param {int} rolling_summary_max_tokens - 摘要本身的 token 上限
        @param {OpenAIChatModel|None} summary_llm - 摘要用 LLM，None 则跳过摘要
        @param {OpenAIChatFormatter|None} summary_formatter - 摘要用格式化器
        """
        super().__init__()
        self.model_name = model_name
        self.max_tool_message_tokens = max_tool_message_tokens
        self.keep_recent_rounds = keep_recent_rounds
        self.store_dir = store_dir
        self.formatter = OpenAIChatFormatter()

        # 滚动摘要
        self._rolling_summary_enabled = rolling_summary_enabled
        self._rolling_summary_max_tokens = rolling_summary_max_tokens
        self._summary_llm = summary_llm
        self._summary_formatter = summary_formatter or OpenAIChatFormatter()
        self._rolling_summary: str = ""

    def _get_token_counter(self) -> TokenCounterBase:
        """返回全局 token 计数器单例。"""
        return _token_counter

    async def _count_tokens(self, text: str) -> int:
        """计算文本的 token 数，失败时降级为字符估算。

        @param {str} text - 待计数文本
        @returns {int} token 数量估算值
        """
        try:
            counter = self._get_token_counter()
            return await counter.count([{"role": "tool", "content": text}])
        except Exception:
            # 降级：中文约 2 字符/token
            return len(text) // 2

    @staticmethod
    def _extract_tool_result_text(block: Any) -> str:
        """从 ToolResultBlock（TypedDict，运行时为 dict）提取纯文本内容。

        @param {Any} block - 内容块
        @returns {str} 文本内容，非工具结果块返回空字符串
        """
        block_type = block.get("type") if isinstance(block, dict) else getattr(block, "type", None)
        if block_type != "tool_result":
            return ""
        output = block.get("output") if isinstance(block, dict) else getattr(block, "output", [])
        if not output:
            return ""
        return "".join(
            (b.get("text", "") if isinstance(b, dict) else getattr(b, "text", ""))
            for b in output
            if (b.get("type") if isinstance(b, dict) else getattr(b, "type", "")) == "text"
        )

    async def add(
        self,
        memories: Any,
        marks: Any = None,
        allow_duplicates: bool = False,
        **kwargs: Any,
    ) -> None:
        """写入消息后，若用户消息数超出轮次限制则触发增量摘要并物理删除旧消息。

        失败处理：如果 LLM 摘要调用失败，不删除消息，下次 add 时重试。
        get_memory 里的轮次截断作为兜底保护仍然保留。
        """
        await super().add(memories, marks=marks, allow_duplicates=allow_duplicates, **kwargs)

        if not self._rolling_summary_enabled or self._summary_llm is None:
            return
        if self.keep_recent_rounds <= 0:
            return

        # 统计当前 content 中 user 消息的位置
        user_indices = [
            i for i, (msg, _marks) in enumerate(self.content)
            if msg.role == "user"
        ]
        if len(user_indices) <= self.keep_recent_rounds:
            return

        # 需要淘汰的部分：保留最近 keep_recent_rounds 轮，前面的全部淘汰
        cutoff = user_indices[-self.keep_recent_rounds]
        evicted_items = self.content[:cutoff]
        if not evicted_items:
            return

        # 过滤掉已被批量压缩标记的消息（marks 中包含 "COMPRESSED"）
        evicted_msgs = [
            msg for msg, msg_marks in evicted_items
            if "COMPRESSED" not in msg_marks
        ]
        if not evicted_msgs:
            # 全是已压缩的，直接物理删除
            self.content = self.content[cutoff:]
            logger.info("Rolling summary: removed %d already-compressed messages", len(evicted_items))
            return

        # 尝试生成增量摘要
        try:
            new_summary = await self._generate_incremental_summary(evicted_msgs)
            self._rolling_summary = new_summary
            self.content = self.content[cutoff:]
            logger.info(
                "Rolling summary: evicted %d messages, summary len=%d",
                len(evicted_items), len(new_summary),
            )
        except Exception as e:
            # 摘要失败：不删除消息，下次 add 时重试
            logger.warning("Rolling summary failed, keeping messages: %s", e)

    async def _generate_incremental_summary(self, evicted_msgs: list[Msg]) -> str:
        """根据旧摘要和被淘汰的消息，调用 LLM 生成更新后的增量摘要。

        @param {list[Msg]} evicted_msgs - 即将被淘汰的消息列表
        @returns {str} 更新后的摘要文本
        """
        # 格式化被淘汰的消息为可读文本
        evicted_text_parts = []
        for msg in evicted_msgs:
            content_text = _flatten_content(msg.content)
            evicted_text_parts.append(f"[{msg.role}] {msg.name or ''}: {content_text}")
        evicted_text = "\n".join(evicted_text_parts)

        previous_summary = self._rolling_summary or "（无）"

        prompt = f"""你是对话摘要助手。请根据以下信息生成一份更新后的对话摘要。

## 之前的摘要
{previous_summary}

## 即将从上下文窗口移除的消息
{evicted_text}

## 要求
生成更新后的摘要，要求：
1. 融合旧摘要和新移除消息中的所有重要信息
2. 保留：用户需求、约束条件、文件路径、技术决策、工具结果、遇到的错误
3. 丢弃：冗长的工具输出细节、重复的来回对话、中间推理过程
4. 控制在 {self._rolling_summary_max_tokens} token 以内
5. 使用以下结构：
   [任务] 用户的核心需求
   [进展] 已完成的工作
   [关键信息] 重要发现和决策
   [待办] 未完成的事项

只输出摘要内容，不要前言。"""

        # 构造 LLM 请求消息
        summary_msg = Msg(name="user", content=prompt, role="user")
        formatted = self._summary_formatter.format_chat([summary_msg])

        # 调用 summary_llm（非流式）
        response = await self._summary_llm(formatted)

        # 提取回复文本
        summary_text = response.get_text_content() if hasattr(response, "get_text_content") else str(response)

        # 检查摘要 token 数，超限则截断
        token_count = await self._count_tokens(summary_text)
        if token_count > self._rolling_summary_max_tokens:
            # 粗略截断：按比例截取
            ratio = self._rolling_summary_max_tokens / token_count
            cut_len = int(len(summary_text) * ratio)
            summary_text = summary_text[:cut_len] + "\n[摘要已截断]"
            logger.info(
                "Rolling summary truncated: %d tokens > %d limit",
                token_count, self._rolling_summary_max_tokens,
            )

        return summary_text

    async def get_memory(self, **kwargs: Any) -> list[Msg]:
        """获取记忆，先由父类处理 mark 过滤和压缩摘要前置，
        再按轮次限制，前置滚动摘要，并截断超长工具消息。

        @returns {list[Msg]} 处理后的消息列表
        """
        # 先让父类处理 exclude_mark / prepend_summary，保证压缩机制正常工作
        msgs = await super().get_memory(**kwargs)

        # 按用户消息数保留最近 keep_recent_rounds 轮（兜底保护，有滚动摘要后应很少触发）
        if self.keep_recent_rounds > 0:
            user_indices = [i for i, m in enumerate(msgs) if m.role == "user"]
            if len(user_indices) > self.keep_recent_rounds:
                cutoff = user_indices[-self.keep_recent_rounds]
                msgs = msgs[cutoff:]

        # 前置滚动摘要（在 _compressed_summary 之后、实际消息之前）
        if self._rolling_summary:
            summary_msg = Msg(
                name="system",
                role="user",
                content=f"<context-summary>\n{self._rolling_summary}\n</context-summary>",
            )
            msgs.insert(0, summary_msg)

        result: list[Msg] = []
        for msg in msgs:
            if not isinstance(msg.content, list):
                result.append(msg)
                continue

            new_blocks: list[Any] = []
            modified = False

            for block in msg.content:
                text = self._extract_tool_result_text(block)
                if not text:
                    new_blocks.append(block)
                    continue

                n_tokens = await self._count_tokens(text)
                if n_tokens <= self.max_tool_message_tokens:
                    new_blocks.append(block)
                    continue

                # 超出阈值：截断并落盘
                try:
                    fpath = Path(self.store_dir) / f"tool_result_{int(time.time() * 1000)}.txt"
                    fpath.parent.mkdir(parents=True, exist_ok=True)
                    fpath.write_text(text, encoding="utf-8")
                    preview = text[: self.max_tool_message_tokens * 2]
                    truncated = (
                        f"{preview}\n\n"
                        f"[内容过长已截断，完整结果({len(text)}字符/{n_tokens} token)"
                        f"已写入: {fpath}]"
                    )
                    # 重建 block，保留原有字段，仅替换 output 文本
                    if isinstance(block, dict):
                        new_block = {
                            **block,
                            "output": [{"type": "text", "text": truncated}],
                        }
                    else:
                        new_block = block
                        new_block.output = [TextBlock(type="text", text=truncated)]
                    new_blocks.append(new_block)
                    modified = True
                    logger.info(
                        "tool_msg_truncated tokens=%d len=%d saved=%s",
                        n_tokens, len(text), str(fpath),
                    )
                except Exception as e:
                    logger.warning("tool_msg_truncate failed: %s", e)
                    new_blocks.append(block)

            if modified:
                # 用截断后的 content 构造新 Msg，保留原始 name / role / metadata
                result.append(
                    Msg(
                        name=msg.name,
                        role=msg.role,
                        content=new_blocks,
                        metadata=getattr(msg, "metadata", None),
                    )
                )
            else:
                result.append(msg)

        return result

    async def retrieve(self, *args: Any, **kwargs: Any) -> None:
        """不支持检索操作。"""
        raise NotImplementedError

    def state_dict(self) -> dict:
        """序列化状态，包含滚动摘要。"""
        state = super().state_dict()
        state["_rolling_summary"] = self._rolling_summary
        return state

    def load_state_dict(self, state_dict: dict, strict: bool = True) -> None:
        """反序列化状态，手动恢复滚动摘要。

        InMemoryMemory.load_state_dict 没有调用 super().load_state_dict()，
        所以 _rolling_summary 必须在这里手动恢复。
        """
        super().load_state_dict(state_dict, strict)
        self._rolling_summary = state_dict.get("_rolling_summary", "")


# ─── PgSession ────────────────────────────────────────────────────────────────

class MySQLSession(SessionBase):
    """MySQL-backed Session implementation."""

    def __init__(self, db_config: dict) -> None:
        self.db_config = db_config

    async def ensure_table(self) -> None:
        database = self.db_config.get("db") or self.db_config.get("database")
        if database:
            server_config = dict(self.db_config)
            server_config.pop("db", None)
            server_config.pop("database", None)
            conn = await aiomysql.connect(**server_config)
            try:
                async with conn.cursor() as cursor:
                    await cursor.execute(
                        f"CREATE DATABASE IF NOT EXISTS `{database}` "
                        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                    )
                await conn.commit()
            finally:
                conn.close()

        conn = await aiomysql.connect(**self.db_config)
        try:
            async with conn.cursor() as cursor:
                await cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS agent_sessions (
                        user_id VARCHAR(255) NOT NULL,
                        session_id VARCHAR(255) NOT NULL,
                        state_json LONGTEXT NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id, session_id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                    """
                )
            await conn.commit()
        finally:
            conn.close()

    async def save_session_state(
        self,
        session_id: str,
        user_id: str = "",
        **state_modules_mapping: StateModule,
    ) -> None:
        """Serialize Agent state and upsert it into MySQL.

        @param {str} session_id - 会话 ID
        @param {str} user_id - 用户 ID
        @param state_modules_mapping - 要保存的 StateModule 实例（关键词参数）
        """
        state = {
            name: module.state_dict()
            for name, module in state_modules_mapping.items()
        }
        conn = await aiomysql.connect(**self.db_config)
        try:
            async with conn.cursor() as cursor:
                await cursor.execute(
                    """
                    INSERT INTO agent_sessions (user_id, session_id, state_json, updated_at)
                    VALUES (%s, %s, %s, NOW())
                    ON DUPLICATE KEY UPDATE state_json = VALUES(state_json), updated_at = NOW()
                    """,
                    (user_id, session_id, json.dumps(state, ensure_ascii=False)),
                )
            await conn.commit()
        finally:
            conn.close()

    async def load_session_state(
        self,
        session_id: str,
        user_id: str = "",
        allow_not_exist: bool = True,
        **state_modules_mapping: StateModule,
    ) -> None:
        """Load Agent state from MySQL and restore each StateModule.

        @param {str} session_id - 会话 ID
        @param {str} user_id - 用户 ID
        @param {bool} allow_not_exist - 记录不存在时是否静默跳过
        @param state_modules_mapping - 要恢复的 StateModule 实例（关键词参数）
        """
        conn = await aiomysql.connect(**self.db_config)
        try:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute(
                    "SELECT state_json FROM agent_sessions WHERE user_id=%s AND session_id=%s",
                    (user_id, session_id),
                )
                row = await cursor.fetchone()
        finally:
            conn.close()

        if row is None:
            if allow_not_exist:
                logger.info(
                    "Session not found (user_id=%s, session_id=%s), starting fresh.",
                    user_id,
                    session_id,
                )
            else:
                raise ValueError(
                    f"Session not found: user_id={user_id}, session_id={session_id}",
                )
            return

        states = json.loads(row["state_json"])
        for name, module in state_modules_mapping.items():
            if name in states:
                module.load_state_dict(states[name])

        logger.info(
            "Loaded session state (user_id=%s, session_id=%s).",
            user_id,
            session_id,
        )


# ─── 配置（从环境变量读取）────────────────────────────────────────────────


# ─── MCP 连接池 ───────────────────────────────────────────────────────────────

class McpConnectionPool:
    """MCP 客户端连接池。

    按 (url, transport) 维护连接队列，支持并发独占使用。
    空闲超过 idle_timeout 秒自动关闭。
    """

    def __init__(self, idle_timeout: float = 300.0) -> None:
        """初始化连接池。

        @param {float} idle_timeout - 空闲超时秒数，默认 5 分钟
        """
        # key → list of (client, last_used_time)，每个 client 只被一个调用者持有
        self._idle: dict[str, list[tuple[HttpStatefulClient, float]]] = {}
        self._lock = asyncio.Lock()
        self.idle_timeout = idle_timeout
        self._cleanup_task: asyncio.Task | None = None

    def _key(self, url: str, transport: str) -> str:
        return f"{transport}://{url}"

    async def start(self) -> None:
        """启动后台清理任务。"""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def _cleanup_loop(self) -> None:
        """定期清理空闲超时的连接。"""
        while True:
            await asyncio.sleep(60)
            await self._evict_idle()

    async def _evict_idle(self) -> None:
        """关闭空闲超时的连接。"""
        now = time.time()
        to_close: list[HttpStatefulClient] = []
        async with self._lock:
            for key in list(self._idle.keys()):
                remaining = []
                for client, last_used in self._idle[key]:
                    if now - last_used > self.idle_timeout:
                        to_close.append(client)
                    else:
                        remaining.append((client, last_used))
                if remaining:
                    self._idle[key] = remaining
                else:
                    del self._idle[key]
        for client in to_close:
            try:
                await client.close(ignore_errors=True)
                logger.info("MCP pool: evicted idle connection")
            except Exception:
                pass

    async def acquire(self, name: str, url: str, transport: str) -> HttpStatefulClient:
        """获取一个 MCP 客户端（独占），优先从空闲池中取。

        从池中取出时检测 is_connected，丢弃已断开的连接。
        注意：is_connected 可能为 True 但底层 stream 已关闭（服务端主动断开），
        此时调用方应通过 discard + 重新 acquire 来处理。

        @param {str} name - MCP 服务器名称
        @param {str} url - MCP 服务器 URL
        @param {str} transport - 传输方式
        @returns {HttpStatefulClient} 独占的客户端实例
        """
        key = self._key(url, transport)
        async with self._lock:
            while key in self._idle and self._idle[key]:
                client, _ = self._idle[key].pop()
                if client.is_connected:
                    logger.info("MCP pool: reusing connection %s (%s)", name, key)
                    return client
                else:
                    logger.warning("MCP pool: discarding disconnected client %s (%s)", name, key)
                    try:
                        await client.close(ignore_errors=True)
                    except Exception:
                        pass

        # 池中没有可用的，新建连接
        client = HttpStatefulClient(name=name, transport=transport, url=url)
        await client.connect()
        logger.info("MCP pool: new connection %s (%s)", name, key)
        return client

    async def release(self, client: HttpStatefulClient, url: str, transport: str) -> None:
        """归还客户端到空闲池。

        @param {HttpStatefulClient} client - 要归还的客户端
        @param {str} url - MCP 服务器 URL
        @param {str} transport - 传输方式
        """
        key = self._key(url, transport)
        async with self._lock:
            if key not in self._idle:
                self._idle[key] = []
            self._idle[key].append((client, time.time()))

    async def discard(self, client: HttpStatefulClient) -> None:
        """丢弃一个失效的客户端（不归还池中）。"""
        try:
            await client.close(ignore_errors=True)
        except Exception:
            pass

    async def shutdown(self) -> None:
        """关闭所有连接，停止清理任务。"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            self._cleanup_task = None
        async with self._lock:
            for key in list(self._idle.keys()):
                for client, _ in self._idle[key]:
                    try:
                        await client.close(ignore_errors=True)
                    except Exception:
                        pass
            self._idle.clear()
        logger.info("MCP pool: all connections closed")


# 全局连接池实例
_mcp_pool = McpConnectionPool(idle_timeout=300.0)


# ─── FastAPI ──────────────────────────────────────────────────────────────────

app = FastAPI(title="WY-Agent API")


@app.on_event("startup")
async def on_startup():
    """启动时初始化 MCP 连接池清理任务。"""
    await MySQLSession(db_config=config.MYSQL_CONFIG).ensure_table()
    await _mcp_pool.start()


@app.on_event("shutdown")
async def on_shutdown():
    """关闭时清理所有 MCP 连接。"""
    await _mcp_pool.shutdown()

# session_id → 正在推理中的 ReActAgent 实例
# 用于 /stop 接口调用 jarvis.interrupt()
_active_agents: dict[str, ReActAgent] = {}
_active_agents_lock = asyncio.Lock()

# session_id → asyncio.Lock，确保同一 session 同一时间只有一个请求在处理
_session_locks: dict[str, asyncio.Lock] = {}
_session_locks_guard = asyncio.Lock()


class McpServerConfig(BaseModel):
    """MCP 服务器配置。"""

    name: str
    """MCP 服务器名称（唯一标识）"""

    url: str
    """MCP 服务器 URL"""

    transport: str = "streamable_http"
    """传输方式：streamable_http 或 sse"""

    enabled_tools: list[str] | None = None
    """工具白名单：为 None 时注册全部工具，否则只注册列表中的工具"""


class SkillConfig(BaseModel):
    """技能配置。"""

    name: str
    """技能名称"""

    dir_path: str
    """技能目录路径（包含 SKILL.md）"""


class ChatRequest(BaseModel):
    """对话请求体。"""

    user_id: str
    """用户 ID"""

    session_id: str
    """会话 ID，同一 session_id 表示追问，新话题换新 ID"""

    message: str
    """用户输入"""

    system_message: str | None = None
    """系统提示词（后端拼接），未传则用默认"""

    mcp_servers: list[McpServerConfig] | None = None
    """MCP 服务器列表（后端从数据库获取），未传则用默认配置"""

    skills: list[SkillConfig] | None = None
    """技能列表（后端从数据库获取），未传则不注册技能"""

    agent_config: dict | None = None
    """Agent 配置（后端从数据库获取），未传则使用环境变量默认值"""


def _sse(data: dict) -> str:
    """将数据包装为 SSE data 行。

    @param {dict} data - 要发送的数据
    @returns {str} SSE 字符串
    """
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _stream_agent(
    user_id: str,
    session_id: str,
    user_input: str,
    system_message: str | None = None,
    mcp_servers: list[McpServerConfig] | None = None,
    skills: list[SkillConfig] | None = None,
    agent_config: dict | None = None,
) -> AsyncGenerator[str, None]:
    """创建 Agent 实例，加载历史，推理，保存状态，流式输出回复。

    @param {str} user_id - 用户 ID
    @param {str} session_id - 会话 ID
    @param {str} user_input - 用户输入
    @param {str|None} system_message - 系统提示词（后端传入），未传用默认
    @param {list|None} mcp_servers - MCP 服务器列表，未传用默认配置
    @param {list|None} skills - 技能列表，未传不注册技能
    @param {dict|None} agent_config - Agent 配置字典，未传使用环境变量默认值
    @yields {str} SSE 格式的流式文本片段
    """
    t_total_start = time.time()
    logger.info(
        "=== stream_agent start === user=%s session=%s msg_len=%d mcp_count=%d",
        user_id, session_id, len(user_input),
        len(mcp_servers) if mcp_servers else 0,
    )
    # 动态配置：优先使用数据库配置，回退到环境变量默认值
    cfg = agent_config or {}
    cfg_model_name = cfg.get("llm_model_name", config.LLM_MODEL_NAME)
    cfg_api_base = cfg.get("llm_api_base", config.LLM_API_BASE)
    cfg_api_key = cfg.get("llm_api_key", config.LLM_API_KEY)
    cfg_stream = cfg.get("llm_stream", config.LLM_STREAM)
    cfg_max_tool_tokens = cfg.get("memory_max_tool_tokens", config.MEMORY_MAX_TOOL_TOKENS)
    cfg_keep_recent_rounds = cfg.get("memory_keep_recent_rounds", config.MEMORY_KEEP_RECENT_ROUNDS)
    cfg_store_dir = cfg.get("memory_store_dir", config.MEMORY_STORE_DIR)
    cfg_plan_enabled = cfg.get("plan_enabled", config.PLAN_ENABLED)
    cfg_plan_max_subtasks = cfg.get("plan_max_subtasks", config.PLAN_MAX_SUBTASKS)
    cfg_compression_threshold = cfg.get("compression_trigger_threshold", config.COMPRESSION_TRIGGER_THRESHOLD)
    cfg_compression_keep_recent = cfg.get("compression_keep_recent", config.COMPRESSION_KEEP_RECENT)
    cfg_react_max_iters = cfg.get("react_max_iters", config.REACT_MAX_ITERS)
    cfg_rolling_summary_enabled = cfg.get("rolling_summary_enabled", config.ROLLING_SUMMARY_ENABLED)
    cfg_rolling_summary_max_tokens = cfg.get("rolling_summary_max_tokens", config.ROLLING_SUMMARY_MAX_TOKENS)
    toolkit = Toolkit()

    # 动态连接 MCP 服务器：使用后端传入的列表（从数据库读取）
    server_configs = []
    if mcp_servers is not None:
        server_configs = [
            {"name": s.name, "url": s.url, "transport": s.transport,
             "enabled_tools": s.enabled_tools}
            for s in mcp_servers
        ]

    mcp_clients: list[tuple[HttpStatefulClient, dict]] = []
    mcp_connect_failures: list[dict] = []
    t_mcp_start = time.time()
    for srv in server_configs:
        try:
            client = await _mcp_pool.acquire(
                name=srv["name"], url=srv["url"], transport=srv["transport"],
            )
            mcp_clients.append((client, srv))
        except Exception as e:
            logger.warning("MCP client connection failed: %s (%s) - %s", srv["name"], srv["url"], e)
            mcp_connect_failures.append({"name": srv["name"], "error": str(e)})
    t_mcp_elapsed = time.time() - t_mcp_start
    logger.info("MCP connections: %d ok, %d failed, %.2fs", len(mcp_clients), len(mcp_connect_failures), t_mcp_elapsed)

    try:
        for i, (client, srv) in enumerate(list(mcp_clients)):
            try:
                await toolkit.register_mcp_client(
                    client,
                    enable_funcs=srv.get("enabled_tools"),
                    namesake_strategy="override",
                )
            except Exception as e:
                # 连接可能是池中取出的过期连接，丢弃后重试一次
                logger.warning(
                    "MCP register failed for %s, retrying with fresh connection: %s",
                    srv["name"], type(e).__name__,
                )
                await _mcp_pool.discard(client)
                try:
                    new_client = HttpStatefulClient(
                        name=srv["name"], transport=srv["transport"], url=srv["url"],
                    )
                    await new_client.connect()
                    mcp_clients[i] = (new_client, srv)
                    await toolkit.register_mcp_client(
                        new_client,
                        enable_funcs=srv.get("enabled_tools"),
                        namesake_strategy="override",
                    )
                except Exception as retry_e:
                    logger.error("MCP retry also failed for %s: %s", srv["name"], retry_e)
                    mcp_connect_failures.append({"name": srv["name"], "error": str(retry_e)})
    except Exception as e:
        import traceback
        logger.error("Failed to register MCP tools: %s\n%s", e, traceback.format_exc())
        # 注册失败时归还所有已获取的客户端，然后清空列表
        for client, srv in reversed(mcp_clients):
            await _mcp_pool.release(client, srv["url"], srv["transport"])
        mcp_clients.clear()

    # ── 诊断日志：打印实际注册的工具列表 ──
    registered_tool_names = list(toolkit.tools.keys()) if hasattr(toolkit, 'tools') else []
    logger.info(
        "Toolkit tools after MCP registration: %d tools = %s",
        len(registered_tool_names),
        registered_tool_names,
    )

    # 发送 MCP 连接失败的警告
    for fail in mcp_connect_failures:
        yield _sse({"type": "warning", "content": f"MCP 服务 {fail['name']} 连接失败: {fail['error']}"})

    # 注册 view_text_file 工具（技能要求 Agent 能读取 SKILL.md 文件）
    try:
        from agentscope.tool import view_text_file
        toolkit.register_tool_function(view_text_file)
    except Exception as e:
        logger.warning("Failed to register view_text_file: %s", e)

    # 注册技能
    if skills:
        for skill_cfg in skills:
            try:
                toolkit.register_agent_skill(skill_cfg.dir_path)
                logger.info("Skill registered: %s (%s)", skill_cfg.name, skill_cfg.dir_path)
            except Exception as e:
                logger.warning("Failed to register skill %s: %s", skill_cfg.name, e)

    reply = None
    interrupted = False
    t_agent_elapsed = 0.0
    try:
        # 判断是否为非 OpenAI 原生接口（如智谱 GLM），这些接口不支持 stream_options
        _gen_kwargs = {}
        if cfg_api_base and "openai.com" not in cfg_api_base:
            _gen_kwargs["stream_options"] = False

        llm = OpenAIChatModel(
            model_name=cfg_model_name,
            api_key=cfg_api_key,
            client_kwargs={"base_url": cfg_api_base},
            stream=cfg_stream,
            generate_kwargs=_gen_kwargs or None,
        )

        # 摘要用 LLM：可配独立模型，默认同主 LLM（强制 stream=False）
        summary_llm = None
        summary_formatter = None
        if cfg_rolling_summary_enabled:
            rs_model = cfg.get("rolling_summary_model_name") or config.ROLLING_SUMMARY_MODEL_NAME or cfg_model_name
            rs_api_base = cfg.get("rolling_summary_api_base") or config.ROLLING_SUMMARY_API_BASE or cfg_api_base
            rs_api_key = cfg.get("rolling_summary_api_key") or config.ROLLING_SUMMARY_API_KEY or cfg_api_key
            summary_llm = OpenAIChatModel(
                model_name=rs_model,
                api_key=rs_api_key,
                client_kwargs={"base_url": rs_api_base},
                stream=False,
            )
            summary_formatter = OpenAIChatFormatter()

        memory = ShortTermMemory(
            model_name=cfg_model_name,
            max_tool_message_tokens=cfg_max_tool_tokens,
            keep_recent_rounds=cfg_keep_recent_rounds,
            store_dir=cfg_store_dir,
            rolling_summary_enabled=cfg_rolling_summary_enabled,
            rolling_summary_max_tokens=cfg_rolling_summary_max_tokens,
            summary_llm=summary_llm,
            summary_formatter=summary_formatter,
        )

        # 计划模块：Agent 自主决定何时创建计划并按步骤执行
        # PlanStorageBase 继承自 StateModule，会随 PgSession 一起持久化
        plan_notebook = (
            PlanNotebook(max_subtasks=cfg_plan_max_subtasks)
            if cfg_plan_enabled
            else None
        )

        sys_prompt = system_message if system_message else ""
        jarvis = ReActAgent(
            name="assistant",
            sys_prompt=sys_prompt,
            model=llm,
            formatter=OpenAIChatFormatter(),
            toolkit=toolkit,
            memory=memory,
            plan_notebook=plan_notebook,
            max_iters=cfg_react_max_iters,
            # 使用全局 token 计数器（优先 HuggingFace tokenizer，兜底字符估算）
            compression_config=ReActAgent.CompressionConfig(
                enable=True,
                agent_token_counter=_token_counter,
                trigger_threshold=cfg_compression_threshold,
                keep_recent=cfg_compression_keep_recent,
            ),
        )
        jarvis.set_console_output_enabled(False)

        session = MySQLSession(db_config=config.MYSQL_CONFIG)

        await session.load_session_state(
            session_id=session_id,
            user_id=user_id,
            agent=jarvis,
        )

        jarvis.set_msg_queue_enabled(True)
        assert jarvis.msg_queue is not None

        # 注册到全局字典，/stop 接口通过 session_id 取到实例调用 interrupt()
        async with _active_agents_lock:
            _active_agents[session_id] = jarvis

        try:
            t_agent_start = time.time()
            agent_task = asyncio.create_task(
                jarvis(Msg(name="user", content=user_input, role="user")),
            )

            # 真正的流式：消费 Agent 内置 msg_queue（由 print() 推送）
            while True:
                if agent_task.done() and jarvis.msg_queue.empty():
                    break

                try:
                    msg, last, speech = await asyncio.wait_for(
                        jarvis.msg_queue.get(),
                        timeout=0.2,
                    )
                except TimeoutError:
                    continue

                payload = {
                    "type": "agent_msg",
                    "msg": msg.to_dict(),
                    "last": last,
                    "speech": speech,
                }
                yield _sse(payload)

            reply = await agent_task
            t_agent_elapsed = time.time() - t_agent_start

            # 判断是否因 interrupt() 而结束（handle_interrupt 返回固定提示消息）
            interrupted = getattr(jarvis, "_interrupted", False)

            await session.save_session_state(
                session_id=session_id,
                user_id=user_id,
                agent=jarvis,
            )
        finally:
            async with _active_agents_lock:
                _active_agents.pop(session_id, None)
    finally:
        # 归还客户端到连接池（LIFO 顺序归还，保持与 AgentScope 的 LIFO 关闭要求一致）
        for client, srv in reversed(mcp_clients):
            await _mcp_pool.release(client, srv["url"], srv["transport"])

    # 最终回复（兜底，确保调用方总能拿到最终文本）
    text = reply.get_text_content() if reply else ""
    t_total_elapsed = time.time() - t_total_start
    logger.info(
        "=== stream_agent done === user=%s session=%s mcp=%.2fs agent=%.2fs total=%.2fs interrupted=%s reply_len=%d",
        user_id, session_id, t_mcp_elapsed,
        t_agent_elapsed,
        t_total_elapsed, interrupted, len(text),
    )
    if interrupted:
        yield _sse({"type": "interrupted", "content": text})
    else:
        yield _sse({"type": "final", "content": text})
    yield "data: [DONE]\n\n"


async def _get_session_lock(session_id: str) -> asyncio.Lock:
    """获取指定 session 的锁（懒创建）。"""
    async with _session_locks_guard:
        if session_id not in _session_locks:
            _session_locks[session_id] = asyncio.Lock()
        return _session_locks[session_id]


@app.post("/agent/chat")
async def chat(req: ChatRequest) -> StreamingResponse:
    """对话接口，支持多轮追问，返回 SSE 流式响应。

    同一 session_id 同一时间只允许一个请求处理，后到的请求等待前一个完成。

    @param {ChatRequest} req - 请求体，包含 user_id、session_id、message
    @returns {StreamingResponse} SSE 流式响应
    """
    session_lock = await _get_session_lock(req.session_id)

    async def guarded_stream():
        async with session_lock:
            async for chunk in _stream_agent(
                req.user_id, req.session_id, req.message,
                req.system_message, req.mcp_servers, req.skills, req.agent_config,
            ):
                yield chunk

    return StreamingResponse(
        guarded_stream(),
        media_type="text/event-stream",
    )


class StopRequest(BaseModel):
    """中断请求体。"""

    session_id: str
    """要中断的会话 ID"""


@app.post("/agent/stop")
async def stop(req: StopRequest) -> dict:
    """中断指定会话正在进行的 Agent 推理。

    调用后 AgentScope 会取消当前 reply 任务，执行 handle_interrupt()
    正确保存记忆和状态后返回中断提示消息，SSE 流以 type=interrupted 结束。

    @param {StopRequest} req - 请求体，包含 session_id
    @returns {dict} 操作结果
    """
    async with _active_agents_lock:
        jarvis = _active_agents.get(req.session_id)

    if jarvis is None:
        return {"status": "not_found", "message": "该会话不存在或已结束"}

    await jarvis.interrupt()
    return {"status": "ok", "message": "中断请求已发送"}


@app.post("/agent/reinit")
async def reinit() -> dict:
    """重新初始化接口（供 backend /reinit-agent 调用）。

    当前架构下每次 /agent/chat 请求均新建 Agent 实例，无需全局重置。
    保留此接口仅为兼容 backend 调用，始终返回成功。

    @returns {dict} 操作结果
    """
    return {"status": "ok", "message": "Agent 无状态模式，无需重新初始化"}


@app.post("/agent/clear-state")
async def clear_session_state(req: dict) -> dict:
    """
    清除指定会话的 Agent 状态

    请求体：
    {
        "session_id": "123",
        "user_id": "456"
    }

    @returns {dict} 操作结果
    """
    try:
        session_id = req.get("session_id")
        user_id = req.get("user_id")

        if not session_id or not user_id:
            return {"status": "error", "message": "缺少必要参数: session_id 或 user_id"}

        conn = await aiomysql.connect(**config.MYSQL_CONFIG)
        try:
            async with conn.cursor() as cursor:
                await cursor.execute(
                    "DELETE FROM agent_sessions WHERE user_id = %s AND session_id = %s",
                    (user_id, session_id),
                )
            await conn.commit()
            logger.info(f"已清除会话状态: user_id={user_id}, session_id={session_id}")
            return {"status": "ok", "message": "会话状态已清除"}
        finally:
            conn.close()
    except Exception as e:
        logger.error(f"清除会话状态失败: {e}")
        return {"status": "error", "message": f"清除会话状态失败: {str(e)}"}


@app.get("/health")
async def health() -> dict:
    """健康检查接口。"""
    return {"status": "ok"}


# ─── MCP 测试接口 ────────────────────────────────────────────────────────────


class McpTestRequest(BaseModel):
    """MCP 测试请求体。"""

    url: str
    """MCP 服务器 URL"""

    transport: str = "streamable_http"
    """传输方式"""

    action: str
    """操作类型：connect / list_tools / call_tool"""

    tool_name: str | None = None
    """工具名称（call_tool 时使用）"""

    tool_params: dict | None = None
    """工具参数（call_tool 时使用）"""


@app.post("/agent/mcp-test")
async def mcp_test(req: McpTestRequest) -> dict:
    """测试 MCP 服务器：连接测试、列出工具、调用工具。

    @param {McpTestRequest} req - 测试请求
    @returns {dict} 测试结果
    """
    client = HttpStatefulClient(
        name=f"test-{int(time.time() * 1000)}",
        transport=req.transport,
        url=req.url,
    )

    try:
        await client.connect()

        if req.action == "connect":
            await client.close(ignore_errors=True)
            return {"status": "ok", "message": "连接成功"}

        elif req.action == "list_tools":
            tools = await client.list_tools()
            tools_data = []
            for tool in tools:
                tools_data.append({
                    "name": tool.name,
                    "description": tool.description or "",
                    "inputSchema": tool.inputSchema if hasattr(tool, 'inputSchema') else {},
                })
            await client.close(ignore_errors=True)
            return {"status": "ok", "tools": tools_data}

        elif req.action == "call_tool":
            if not req.tool_name:
                await client.close(ignore_errors=True)
                return {"status": "error", "message": "缺少 tool_name 参数"}

            tool_func = await client.get_callable_function(
                req.tool_name,
                wrap_tool_result=False,
            )
            result = await tool_func(**(req.tool_params or {}))

            # 提取结果文本
            result_content = []
            if hasattr(result, 'content') and result.content:
                for item in result.content:
                    if hasattr(item, 'text'):
                        result_content.append(item.text)
                    elif isinstance(item, dict) and item.get('text'):
                        result_content.append(item['text'])
                    else:
                        result_content.append(str(item))
            else:
                result_content.append(str(result))

            await client.close(ignore_errors=True)
            return {"status": "ok", "result": result_content}

        else:
            await client.close(ignore_errors=True)
            return {"status": "error", "message": f"未知操作: {req.action}"}

    except Exception as e:
        try:
            await client.close(ignore_errors=True)
        except Exception:
            pass
        logger.error("MCP test failed: %s", e)
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    import uvicorn

    # reload=True 会把 worker 启动为独立子进程，Windows 下 ProactorEventLoop 设置无法传播
    # 开发阶段保持 reload=False，修改代码后手动重启即可
    uvicorn.run("app:app", host=config.SERVER_HOST, port=config.SERVER_PORT, reload=False)
