from db_utils import RealDictCursor, connect
from typing import List, Dict, Optional
import logging
from datetime import datetime, timedelta
from mcp_server_manager import McpServerManager
from agent_profile_manager import AgentProfileManager
from skill_manager import SkillManager
from user_manager import UserManager
from agent_config_manager import AgentConfigManager

class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, db_config: Dict[str, str]):
        """初始化数据库连接配置"""
        self.db_config = db_config
        self.logger = logging.getLogger(__name__)
        # 初始化 MCP 服务器管理器（先创建 mcp_servers 基础表）
        self.mcp_server_manager = McpServerManager(db_config)
        # 初始化智能体配置管理器
        self.agent_profile_manager = AgentProfileManager(db_config)
        # 初始化技能管理器
        self.skill_manager = SkillManager(db_config)
        # 初始化用户管理器（创建 user_groups 和 user_mcp_permissions 表）
        self.user_manager = UserManager(db_config)
        # 初始化 Agent Server 配置管理器
        self.agent_config_manager = AgentConfigManager(db_config)
        # 创建依赖 user_groups 的 mcp_server_group_permissions 表
        self.mcp_server_manager.ensure_group_permissions_table()
        # 创建依赖 user_groups 的 agent_profile_group_permissions 表
        self.agent_profile_manager.ensure_group_permissions_table()
    
    def get_connection(self):
        """获取数据库连接"""
        try:
            connection = connect(self.db_config)
            return connection
        except Exception as e:
            self.logger.error(f"数据库连接失败: {e}")
            raise
    
    def _get_shanghai_time(self):
        """获取上海时间（UTC+8）"""
        shanghai_time = datetime.utcnow() + timedelta(hours=8)
        return shanghai_time
    
    def authenticate_user(self, username: str, password: str) -> Optional[int]:
        """用户认证，返回用户ID"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT id FROM users WHERE username = %s AND password = %s",
                        (username, password)
                    )
                    result = cursor.fetchone()
                    return result[0] if result else None
        except Exception as e:
            self.logger.error(f"用户认证失败: {e}")
            return None
    
    def create_conversation(self, user_id: int, title: str, agent_profile_id: int = None) -> Optional[int]:
        """创建新会话"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 使用上海时间
                    shanghai_time = self._get_shanghai_time()
                    cursor.execute(
                        "INSERT INTO sessions (user_id, title, created_at, agent_profile_id) VALUES (%s, %s, %s, %s) RETURNING id",
                        (user_id, title, shanghai_time, agent_profile_id)
                    )
                    result = cursor.fetchone()
                    conn.commit()
                    return result[0] if result else None
        except Exception as e:
            self.logger.error(f"创建会话失败: {e}")
            return None
    
    def save_chat_message(self, conversation_id: int, user_message: str, assistant_message: str) -> Optional[int]:
        """保存聊天消息，返回消息ID"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 使用上海时间
                    shanghai_time = self._get_shanghai_time()
                    cursor.execute(
                        "INSERT INTO messages (conversation_id, user_message, assistant_message, created_at) VALUES (%s, %s, %s, %s) RETURNING id",
                        (conversation_id, user_message, assistant_message, shanghai_time)
                    )
                    message_id = cursor.fetchone()[0]
                    conn.commit()
                    return message_id  # 返回消息ID
        except Exception as e:
            self.logger.error(f"保存聊天消息失败: {e}")
            return None  # 失败时返回None
    
    def get_conversation_history(self, conversation_id: int) -> List[Dict]:
        """获取会话历史"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT user_message, assistant_message, created_at FROM messages WHERE conversation_id = %s AND is_deleted = 0 ORDER BY created_at",
                        (conversation_id,)
                    )
                    return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"获取会话历史失败: {e}")
            return []
    
    def get_user_conversations(self, user_id: int) -> List[Dict]:
        """获取用户的所有会话（排除已删除的），包含智能体信息"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT s.id, s.title, s.created_at,
                               s.agent_profile_id,
                               ap.name as agent_name,
                               ap.icon as agent_icon
                        FROM sessions s
                        LEFT JOIN agent_profiles ap ON s.agent_profile_id = ap.id
                        WHERE s.user_id = %s AND s.is_deleted = 0
                        ORDER BY s.created_at DESC
                    """, (user_id,))
                    return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"获取用户会话失败: {e}")
            return []
    
    def search_user_conversations(self, user_id: int, query: str) -> List[Dict]:
        """
        搜索用户的会话（根据用户提问内容），包含智能体信息
        只搜索用户自己的提问（user_message字段），不搜索AI回答

        Args:
            user_id: 用户ID
            query: 搜索关键词

        Returns:
            匹配的会话列表，包含会话ID、标题、创建时间、匹配的消息片段
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT DISTINCT
                            s.id,
                            s.title,
                            s.created_at,
                            m.user_message as matched_message,
                            s.agent_profile_id,
                            ap.name as agent_name,
                            ap.icon as agent_icon
                        FROM sessions s
                        INNER JOIN messages m ON s.id = m.conversation_id
                        LEFT JOIN agent_profiles ap ON s.agent_profile_id = ap.id
                        WHERE s.user_id = %s
                            AND s.is_deleted = 0
                            AND m.is_deleted = 0
                            AND m.user_message ILIKE %s
                        ORDER BY s.created_at DESC
                    """, (user_id, f'%{query}%'))
                    
                    results = cursor.fetchall()
                    
                    # 去重：如果同一个会话有多条匹配的消息，只保留第一条
                    seen_ids = set()
                    unique_results = []
                    for result in results:
                        if result['id'] not in seen_ids:
                            seen_ids.add(result['id'])
                            unique_results.append(result)
                    
                    return unique_results
        except Exception as e:
            self.logger.error(f"搜索用户会话失败: {e}")
            return []
    
    def update_conversation_title(self, conversation_id: int, title: str) -> bool:
        """更新会话标题"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "UPDATE sessions SET title = %s WHERE id = %s",
                        (title, conversation_id)
                    )
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"更新会话标题失败: {e}")
            return False
    
    def soft_delete_conversation(self, conversation_id: int) -> bool:
        """软删除会话"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 软删除会话
                    shanghai_time = self._get_shanghai_time()
                    cursor.execute(
                        "UPDATE sessions SET is_deleted = 1, deleted_at = %s WHERE id = %s",
                        (shanghai_time, conversation_id)
                    )
                    # 软删除会话下的所有消息
                    cursor.execute(
                        "UPDATE messages SET is_deleted = 1, deleted_at = %s WHERE conversation_id = %s",
                        (shanghai_time, conversation_id)
                    )
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"软删除会话失败: {e}")
            return False
    
    def get_conversation_owner(self, conversation_id: int) -> Optional[int]:
        """获取会话的所有者用户ID"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT user_id FROM sessions WHERE id = %s",
                        (conversation_id,)
                    )
                    result = cursor.fetchone()
                    return result[0] if result else None
        except Exception as e:
            self.logger.error(f"获取会话所有者失败: {e}")
            return None

    def get_message_by_id(self, message_id: int) -> Optional[Dict]:
        """获取单条消息的详细信息"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT id, conversation_id, user_message, assistant_message, created_at, is_deleted FROM messages WHERE id = %s",
                        (message_id,)
                    )
                    result = cursor.fetchone()
                    return dict(result) if result else None
        except Exception as e:
            self.logger.error(f"获取消息失败: {e}")
            return None

    def update_user_message(self, message_id: int, new_content: str) -> bool:
        """更新用户消息内容"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "UPDATE messages SET user_message = %s WHERE id = %s",
                        (new_content, message_id)
                    )
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"更新用户消息失败: {e}")
            return False

    def delete_message_and_after(self, conversation_id: int, message_id: int) -> int:
        """
        删除指定消息及其之后的所有消息（软删除）
        返回被删除的消息数量
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 获取消息的创建时间
                    cursor.execute(
                        "SELECT created_at FROM messages WHERE id = %s AND conversation_id = %s",
                        (message_id, conversation_id)
                    )
                    result = cursor.fetchone()
                    if not result:
                        return 0

                    message_created_at = result[0]
                    shanghai_time = self._get_shanghai_time()

                    # 删除该消息及之后的所有消息（软删除）
                    cursor.execute(
                        """UPDATE messages
                           SET is_deleted = 1, deleted_at = %s
                           WHERE conversation_id = %s AND created_at >= %s AND is_deleted = 0""",
                        (shanghai_time, conversation_id, message_created_at)
                    )
                    deleted_count = cursor.rowcount
                    conn.commit()
                    return deleted_count
        except Exception as e:
            self.logger.error(f"删除消息及之后的消息失败: {e}")
            return 0

    def delete_conversation(self, conversation_id: int, user_id: int) -> bool:
        """删除会话（需要验证所有权）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 先验证所有权
                    cursor.execute(
                        "SELECT id FROM sessions WHERE id = %s AND user_id = %s",
                        (conversation_id, user_id)
                    )
                    if not cursor.fetchone():
                        return False  # 无权删除
                    
                    # 删除会话（messages表会通过外键级联删除）
                    cursor.execute(
                        "DELETE FROM sessions WHERE id = %s",
                        (conversation_id,)
                    )
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"删除会话失败: {e}")
            return False
    
    def get_all_users(self) -> List[Dict]:
        """获取所有用户（管理员功能）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT id, username, full_name, role, daily_chat_limit, is_active, created_at, last_login FROM users ORDER BY created_at DESC"
                    )
                    return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"获取用户列表失败: {e}")
            return []
    
    def update_user_limits(self, user_id: int, daily_limit: int) -> bool:
        """更新用户对话次数限制"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "UPDATE users SET daily_chat_limit = %s WHERE id = %s",
                        (daily_limit, user_id)
                    )
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"更新用户限制失败: {e}")
            return False
    
    def get_user_usage_today(self, user_id: int) -> int:
        """获取用户今日使用次数"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    today = datetime.now().date()
                    cursor.execute(
                        "SELECT daily_count FROM user_usage_stats WHERE user_id = %s AND usage_date = %s",
                        (user_id, today)
                    )
                    result = cursor.fetchone()
                    return result[0] if result else 0
        except Exception as e:
            self.logger.error(f"获取用户今日使用次数失败: {e}")
            return 0
    
    def get_user_usage_this_month(self, user_id: int) -> int:
        """获取用户本月使用次数"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    today = datetime.now().date()
                    first_day_of_month = today.replace(day=1)
                    cursor.execute(
                        "SELECT SUM(daily_count) FROM user_usage_stats WHERE user_id = %s AND usage_date >= %s",
                        (user_id, first_day_of_month)
                    )
                    result = cursor.fetchone()
                    return result[0] if result and result[0] else 0
        except Exception as e:
            self.logger.error(f"获取用户本月使用次数失败: {e}")
            return 0
    
    def increment_user_usage(self, user_id: int) -> bool:
        """增加用户使用次数"""
        try:
            print(f"increment_user_usage: 开始增加用户 {user_id} 的使用次数")
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    today = datetime.now().date()
                    print(f"increment_user_usage: 今日日期: {today}")
                    
                    # 先检查表是否存在
                    cursor.execute("""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables 
                            WHERE table_name = 'user_usage_stats'
                        ) as table_exists
                    """)
                    result = cursor.fetchone()
                    table_exists = result[0] if result else False
                    print(f"increment_user_usage: user_usage_stats表存在: {table_exists}")
                    
                    if not table_exists:
                        print("increment_user_usage: user_usage_stats表不存在，创建表")
                        cursor.execute("""
                            CREATE TABLE user_usage_stats (
                                id SERIAL PRIMARY KEY,
                                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                                usage_date DATE NOT NULL,
                                daily_count INTEGER DEFAULT 0,
                                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                                UNIQUE(user_id, usage_date)
                            )
                        """)
                        conn.commit()
                        print("increment_user_usage: user_usage_stats表创建成功")
                    
                    # 使用UPSERT操作，只更新每日计数
                    print(f"increment_user_usage: 执行UPSERT操作")
                    cursor.execute("""
                        INSERT INTO user_usage_stats (user_id, usage_date, daily_count)
                        VALUES (%s, %s, 1)
                        ON CONFLICT (user_id, usage_date)
                        DO UPDATE SET 
                            daily_count = user_usage_stats.daily_count + 1
                    """, (user_id, today))
                    conn.commit()
                    print(f"increment_user_usage: 用户 {user_id} 使用次数增加成功")
                    return True
        except Exception as e:
            print(f"increment_user_usage: 增加用户使用次数失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def check_user_limits(self, user_id: int) -> Dict[str, bool]:
        """检查用户是否超出限制（用户限额 > 组限额 > 默认50）"""
        try:
            print(f"check_user_limits: 开始检查用户 {user_id}")
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # 获取用户限制 + 组限制
                    print(f"check_user_limits: 查询用户 {user_id} 的限制信息")
                    cursor.execute("""
                        SELECT u.daily_chat_limit, g.daily_chat_limit AS group_daily_limit
                        FROM users u
                        LEFT JOIN user_groups g ON u.group_id = g.id
                        WHERE u.id = %s
                    """, (user_id,))
                    limits = cursor.fetchone()
                    print(f"check_user_limits: 用户限制查询结果: {limits}")
                    if not limits:
                        print(f"check_user_limits: 用户 {user_id} 不存在")
                        return {"daily_exceeded": True, "monthly_exceeded": True}

                    # 限额优先级：用户自身 > 组 > 默认50
                    user_limit = limits.get('daily_chat_limit')
                    group_limit = limits.get('group_daily_limit')
                    if user_limit is not None:
                        daily_limit = user_limit
                    elif group_limit is not None:
                        daily_limit = group_limit
                    else:
                        daily_limit = 50
                    print(f"check_user_limits: 用户限制 - 日限制={daily_limit}")

                    # 检查今日使用次数
                    today = datetime.now().date()
                    print(f"check_user_limits: 检查今日使用次数，日期: {today}")

                    # 先检查user_usage_stats表是否存在
                    cursor.execute("""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables
                            WHERE table_name = 'user_usage_stats'
                        ) as table_exists
                    """)
                    result = cursor.fetchone()
                    table_exists = result['table_exists'] if result else False
                    print(f"check_user_limits: user_usage_stats表存在: {table_exists}")

                    if table_exists:
                        cursor.execute(
                            "SELECT daily_count FROM user_usage_stats WHERE user_id = %s AND usage_date = %s",
                            (user_id, today)
                        )
                        today_usage = cursor.fetchone()
                        daily_count = today_usage['daily_count'] if today_usage else 0
                        print(f"check_user_limits: 今日使用次数: {daily_count}")
                    else:
                        print("check_user_limits: user_usage_stats表不存在，使用默认值")
                        daily_count = 0

                    daily_exceeded = daily_count >= daily_limit

                    print(f"check_user_limits: 检查结果 - 日限制超出: {daily_exceeded}")

                    return {
                        "daily_exceeded": daily_exceeded,
                        "monthly_exceeded": False,
                        "daily_count": daily_count,
                        "monthly_count": 0,
                        "daily_limit": daily_limit,
                        "monthly_limit": 1000
                    }
        except Exception as e:
            print(f"check_user_limits: 检查用户限制失败: {e}")
            import traceback
            traceback.print_exc()
            # 如果检查失败，返回默认值，不阻止用户使用
            return {
                "daily_exceeded": False, 
                "monthly_exceeded": False,
                "daily_count": 0,
                "monthly_count": 0,
                "daily_limit": 50,
                "monthly_limit": 1000
            }
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        """根据用户ID获取用户信息（含用户组信息）"""
        return self.user_manager.get_user_by_id(user_id)
    
    def save_message_feedback(self, message_id: int, conversation_id: int, user_id: int, 
                             feedback_type: int, feedback_text: Optional[str] = None) -> bool:
        """
        保存消息反馈（点赞/点踩）
        使用 UPSERT 逻辑：如果已存在则更新
        
        Args:
            message_id: 消息ID
            conversation_id: 会话ID
            user_id: 用户ID
            feedback_type: 反馈类型（1=点赞, -1=点踩）
            feedback_text: 点踩时的问题描述（可选）
            
        Returns:
            是否保存成功
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    shanghai_time = self._get_shanghai_time()
                    cursor.execute("""
                        INSERT INTO message_feedback 
                            (message_id, conversation_id, user_id, feedback_type, feedback_text, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (message_id, user_id) 
                        DO UPDATE SET 
                            feedback_type = EXCLUDED.feedback_type,
                            feedback_text = EXCLUDED.feedback_text,
                            updated_at = EXCLUDED.created_at
                    """, (message_id, conversation_id, user_id, feedback_type, feedback_text, shanghai_time))
                    
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"保存消息反馈失败: {e}")
            return False
    
    def get_message_feedback(self, message_id: int, user_id: int) -> Optional[Dict]:
        """
        获取用户对某条消息的反馈
        
        Args:
            message_id: 消息ID
            user_id: 用户ID
            
        Returns:
            反馈信息字典，如果不存在则返回None
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT id, feedback_type, feedback_text, created_at, updated_at
                        FROM message_feedback
                        WHERE message_id = %s AND user_id = %s
                    """, (message_id, user_id))
                    
                    result = cursor.fetchone()
                    return dict(result) if result else None
        except Exception as e:
            self.logger.error(f"获取消息反馈失败: {e}")
            return None
    
    def get_message_feedback_all(self, message_id: int) -> List[Dict]:
        """
        获取某条消息的所有反馈（管理员审计使用）
        
        Args:
            message_id: 消息ID
            
        Returns:
            该消息的所有反馈列表
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT id, user_id, feedback_type, feedback_text, created_at, updated_at
                        FROM message_feedback
                        WHERE message_id = %s
                        ORDER BY created_at DESC
                    """, (message_id,))
                    
                    results = cursor.fetchall()
                    return [dict(row) for row in results] if results else []
        except Exception as e:
            self.logger.error(f"获取消息所有反馈失败: {e}")
            return []
    
    def get_conversation_history_with_ids(self, conversation_id: int) -> List[Dict]:
        """
        获取会话历史（包含消息ID）
        
        Args:
            conversation_id: 会话ID
            
        Returns:
            消息列表，每条消息包含id, user_message, assistant_message, created_at
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(
                        "SELECT id, user_message, assistant_message, created_at FROM messages WHERE conversation_id = %s AND is_deleted = 0 ORDER BY created_at",
                        (conversation_id,)
                    )
                    return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"获取会话历史失败: {e}")
            return []
    
    # ========== MCP 服务器管理相关方法（委托给 McpServerManager） ==========

    def get_all_mcp_servers(self) -> List[Dict]:
        """获取所有 MCP 服务器（委托给 McpServerManager）"""
        return self.mcp_server_manager.get_all_mcp_servers()

    def get_active_mcp_servers(self) -> List[Dict]:
        """获取所有启用的 MCP 服务器（委托给 McpServerManager）"""
        return self.mcp_server_manager.get_active_mcp_servers()

    def get_mcp_server_by_id(self, server_id: int) -> Optional[Dict]:
        """根据 ID 获取 MCP 服务器（委托给 McpServerManager）"""
        return self.mcp_server_manager.get_mcp_server_by_id(server_id)

    def create_mcp_server(self, name: str, url: str, transport: str = 'streamable_http',
                          description: str = '', created_by: int = None) -> Optional[Dict]:
        """创建 MCP 服务器（委托给 McpServerManager）"""
        return self.mcp_server_manager.create_mcp_server(name, url, transport, description, created_by)

    def update_mcp_server(self, server_id: int, **kwargs) -> Optional[Dict]:
        """更新 MCP 服务器（委托给 McpServerManager）"""
        return self.mcp_server_manager.update_mcp_server(server_id, **kwargs)

    def delete_mcp_server(self, server_id: int) -> bool:
        """删除 MCP 服务器（委托给 McpServerManager）"""
        return self.mcp_server_manager.delete_mcp_server(server_id)

    def toggle_mcp_server_active(self, server_id: int, is_active: bool) -> bool:
        """切换 MCP 服务器启用/停用状态（委托给 McpServerManager）"""
        return self.mcp_server_manager.toggle_mcp_server_active(server_id, is_active)

    def update_tool_descriptions(self, server_id: int, tool_descriptions: str) -> bool:
        """更新 MCP 服务器工具自定义描述（委托给 McpServerManager）"""
        return self.mcp_server_manager.update_tool_descriptions(server_id, tool_descriptions)

    # ========== 智能体配置管理相关方法（委托给 AgentProfileManager） ==========

    def get_all_agent_profiles(self):
        return self.agent_profile_manager.get_all_profiles()

    def get_active_agent_profiles(self):
        return self.agent_profile_manager.get_active_profiles()

    def get_agent_profile_by_id(self, profile_id: int):
        return self.agent_profile_manager.get_profile_by_id(profile_id)

    def get_default_agent_profile(self):
        return self.agent_profile_manager.get_default_profile()

    def create_agent_profile(self, name, description='', icon='🤖', system_prompt=None, mcp_server_ids=None, skill_ids=None, created_by=None):
        return self.agent_profile_manager.create_profile(name, description, icon, system_prompt, mcp_server_ids, skill_ids, created_by)

    def update_agent_profile(self, profile_id: int, **kwargs):
        return self.agent_profile_manager.update_profile(profile_id, **kwargs)

    def delete_agent_profile(self, profile_id: int):
        return self.agent_profile_manager.delete_profile(profile_id)

    def toggle_agent_profile_active(self, profile_id: int, is_active: bool):
        return self.agent_profile_manager.toggle_active(profile_id, is_active)

    def get_conversation_profile_id(self, conversation_id: int):
        return self.agent_profile_manager.get_conversation_profile_id(conversation_id)

    def get_conversation_ids_by_agent_profile(self, agent_profile_id: int) -> list:
        """查询某个智能体配置关联的所有会话ID"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT id FROM sessions WHERE agent_profile_id = %s AND is_deleted = 0",
                        (agent_profile_id,)
                    )
                    return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"查询智能体关联会话失败: {e}")
            return []

    def get_user_agent_profiles(self, user_id: int):
        """获取用户创建的智能体列表（委托给 AgentProfileManager）"""
        return self.agent_profile_manager.get_user_agent_profiles(user_id)

    def create_user_agent_profile(self, user_id: int, name: str, description: str = '', icon: str = '🤖',
                                   mcp_server_ids=None, system_prompt=None, skill_ids=None, status: str = 'draft'):
        """用户创建智能体（委托给 AgentProfileManager）"""
        return self.agent_profile_manager.create_user_agent_profile(
            user_id, name, description, icon, mcp_server_ids, system_prompt, skill_ids, status
        )

    def update_user_agent_profile(self, user_id: int, profile_id: int, **kwargs):
        """用户更新自己创建的智能体（委托给 AgentProfileManager）"""
        return self.agent_profile_manager.update_user_agent_profile(user_id, profile_id, **kwargs)

    def delete_user_agent_profile(self, user_id: int, profile_id: int):
        """用户删除自己创建的智能体（委托给 AgentProfileManager）"""
        return self.agent_profile_manager.delete_user_agent_profile(user_id, profile_id)

    # ========== 技能管理相关方法（委托给 SkillManager） ==========

    def get_all_skills(self) -> List[Dict]:
        """获取所有技能（委托给 SkillManager）"""
        return self.skill_manager.get_all_skills()

    def get_skill_by_id(self, skill_id: int) -> Optional[Dict]:
        """根据 ID 获取技能（委托给 SkillManager）"""
        return self.skill_manager.get_skill_by_id(skill_id)

    def get_active_skills(self) -> List[Dict]:
        """获取所有启用的技能（委托给 SkillManager）"""
        return self.skill_manager.get_active_skills()

    def create_skill(self, name: str, content: str = '', description: str = '',
                     created_by: int = None) -> Optional[Dict]:
        """创建技能（委托给 SkillManager）"""
        return self.skill_manager.create_skill(name, content, description, created_by)

    def update_skill(self, skill_id: int, **kwargs) -> Optional[Dict]:
        """更新技能（委托给 SkillManager）"""
        return self.skill_manager.update_skill(skill_id, **kwargs)

    def delete_skill(self, skill_id: int) -> bool:
        """删除技能（委托给 SkillManager）"""
        return self.skill_manager.delete_skill(skill_id)

    def toggle_skill_active(self, skill_id: int, is_active: bool) -> bool:
        """切换技能启用/停用状态（委托给 SkillManager）"""
        return self.skill_manager.toggle_skill_active(skill_id, is_active)

    # ========== 用户管理相关方法（委托给 UserManager） ==========

    def get_all_users_with_groups(self) -> List[Dict]:
        """获取所有用户（含用户组信息，委托给 UserManager）"""
        return self.user_manager.get_all_users()

    def create_user_full(self, username: str, password: str, full_name: str = '',
                         role: str = 'user', daily_chat_limit: int = 50,
                         is_active: bool = True, group_id: int = None) -> Optional[Dict]:
        """创建用户（委托给 UserManager）"""
        return self.user_manager.create_user(username, password, full_name, role,
                                              daily_chat_limit, is_active, group_id)

    def update_user_full(self, user_id: int, **kwargs) -> Optional[Dict]:
        """更新用户信息（委托给 UserManager）"""
        return self.user_manager.update_user(user_id, **kwargs)

    def toggle_user_active(self, user_id: int, is_active: bool) -> bool:
        """切换用户启用/禁用状态（委托给 UserManager）"""
        return self.user_manager.toggle_user_active(user_id, is_active)

    def reset_user_password(self, user_id: int, new_password: str) -> bool:
        """重置用户密码（委托给 UserManager）"""
        return self.user_manager.reset_password(user_id, new_password)

    def get_all_user_groups(self) -> List[Dict]:
        """获取所有用户组（含成员数，委托给 UserManager）"""
        return self.user_manager.get_all_groups()

    def create_user_group(self, name: str, description: str = '',
                          daily_chat_limit: int = 50) -> Optional[Dict]:
        """创建用户组（委托给 UserManager）"""
        return self.user_manager.create_group(name, description, daily_chat_limit)

    def update_user_group(self, group_id: int, **kwargs) -> Optional[Dict]:
        """更新用户组（委托给 UserManager）"""
        return self.user_manager.update_group(group_id, **kwargs)

    def delete_user_group(self, group_id: int) -> Dict:
        """删除用户组（委托给 UserManager）"""
        return self.user_manager.delete_group(group_id)

    def assign_users_to_group(self, group_id: int, user_ids: List[int]) -> bool:
        """将指定用户分配到用户组（委托给 UserManager）"""
        return self.user_manager.assign_users_to_group(group_id, user_ids)

    def get_group_member_ids(self, group_id: int) -> List[int]:
        """获取用户组的成员ID列表（委托给 UserManager）"""
        return self.user_manager.get_group_member_ids(group_id)

    def get_user_mcp_server_ids(self, user_id: int) -> List[int]:
        """获取用户已分配的 MCP 服务器 ID 列表（委托给 UserManager）"""
        return self.user_manager.get_user_mcp_server_ids(user_id)

    def set_user_mcp_permissions(self, user_id: int, mcp_server_ids: List[int]) -> bool:
        """全量替换用户的 MCP 服务器权限（委托给 UserManager）"""
        return self.user_manager.set_user_mcp_permissions(user_id, mcp_server_ids)

    def get_user_permitted_mcp_servers(self, user_id: int) -> List[Dict]:
        """获取用户被允许使用的活跃 MCP 服务器列表（委托给 UserManager）"""
        return self.user_manager.get_user_permitted_mcp_servers(user_id)

    def get_mcp_server_permissions(self, server_id: int) -> Dict:
        """获取 MCP 服务的用户+用户组权限（委托给 McpServerManager）"""
        return {
            "user_ids": self.mcp_server_manager.get_mcp_server_permitted_user_ids(server_id),
            "group_ids": self.mcp_server_manager.get_mcp_server_permitted_group_ids(server_id),
        }

    def set_mcp_server_permissions(self, server_id: int, user_ids: List[int], group_ids: List[int]) -> bool:
        """全量替换 MCP 服务的用户+用户组权限（委托给 McpServerManager）"""
        return self.mcp_server_manager.set_mcp_server_permissions(server_id, user_ids, group_ids)

    def get_agent_profile_permissions(self, profile_id: int) -> Dict:
        """获取智能体的用户+用户组权限（委托给 AgentProfileManager）"""
        return {
            "user_ids": self.agent_profile_manager.get_agent_profile_permitted_user_ids(profile_id),
            "group_ids": self.agent_profile_manager.get_agent_profile_permitted_group_ids(profile_id),
        }

    def set_agent_profile_permissions(self, profile_id: int, user_ids: List[int], group_ids: List[int]) -> bool:
        """全量替换智能体的用户+用户组权限（委托给 AgentProfileManager）"""
        return self.agent_profile_manager.set_agent_profile_permissions(profile_id, user_ids, group_ids)

    def get_user_permitted_agent_profiles(self, user_id: int) -> List[Dict]:
        """获取用户被允许使用的活跃智能体列表（委托给 UserManager）"""
        return self.user_manager.get_user_permitted_agent_profiles(user_id)

    # ========== Agent Server 配置管理相关方法（委托给 AgentConfigManager） ==========

    def get_all_agent_config(self) -> List[Dict]:
        """获取所有 Agent 配置（委托给 AgentConfigManager）"""
        return self.agent_config_manager.get_all_config()

    def get_agent_config_dict(self) -> Dict:
        """获取 Agent 配置字典 {key: typed_value}（委托给 AgentConfigManager）"""
        return self.agent_config_manager.get_config_dict()

    def update_agent_config(self, key: str, value: str) -> bool:
        """更新单个 Agent 配置（委托给 AgentConfigManager）"""
        return self.agent_config_manager.update_config(key, value)

    def update_agent_configs_batch(self, updates: Dict[str, str]) -> bool:
        """批量更新 Agent 配置（委托给 AgentConfigManager）"""
        return self.agent_config_manager.update_configs_batch(updates)

    # ========== 运营监控相关方法 ==========

    def get_monitor_overview(self) -> Dict:
        """获取运营监控概览数据"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    shanghai_time = self._get_shanghai_time()
                    today = shanghai_time.date()
                    month_start = today.replace(day=1)

                    # 今日对话数
                    cursor.execute(
                        "SELECT COUNT(*) as cnt FROM sessions WHERE created_at::date = %s AND is_deleted = 0",
                        (today,)
                    )
                    today_conversations = cursor.fetchone()['cnt']

                    # 本月对话数
                    cursor.execute(
                        "SELECT COUNT(*) as cnt FROM sessions WHERE created_at >= %s AND is_deleted = 0",
                        (month_start,)
                    )
                    month_conversations = cursor.fetchone()['cnt']

                    # 总对话数
                    cursor.execute("SELECT COUNT(*) as cnt FROM sessions WHERE is_deleted = 0")
                    total_conversations = cursor.fetchone()['cnt']

                    # 今日活跃用户
                    cursor.execute(
                        "SELECT COUNT(DISTINCT user_id) as cnt FROM sessions WHERE created_at::date = %s AND is_deleted = 0",
                        (today,)
                    )
                    today_active_users = cursor.fetchone()['cnt']

                    # 反馈统计
                    cursor.execute("SELECT COUNT(*) as cnt FROM message_feedback WHERE feedback_type = 1")
                    total_likes = cursor.fetchone()['cnt']
                    cursor.execute("SELECT COUNT(*) as cnt FROM message_feedback WHERE feedback_type = -1")
                    total_dislikes = cursor.fetchone()['cnt']
                    total_feedback = total_likes + total_dislikes
                    approval_rate = round(total_likes / total_feedback * 100, 1) if total_feedback > 0 else 0

                    # 最近10条点踩
                    cursor.execute("""
                        SELECT mf.feedback_text, mf.created_at, mf.conversation_id, mf.message_id,
                               mf.user_id,
                               u.username, u.full_name,
                               LEFT(m.user_message, 100) as message_preview
                        FROM message_feedback mf
                        JOIN messages m ON mf.message_id = m.id
                        JOIN sessions s ON mf.conversation_id = s.id
                        JOIN users u ON mf.user_id = u.id
                        WHERE mf.feedback_type = -1
                        ORDER BY mf.created_at DESC
                        LIMIT 10
                    """)
                    recent_dislikes = [dict(row) for row in cursor.fetchall()]

                    # 用户统计排行
                    cursor.execute("""
                        SELECT u.id as user_id, u.username, u.full_name,
                            COALESCE(t.today_count, 0) as today_count,
                            COALESCE(m.month_count, 0) as month_count,
                            COALESCE(a.total_count, 0) as total_count,
                            COALESCE(ag.agent_count, 0) as agent_count,
                            a.last_active
                        FROM users u
                        LEFT JOIN (
                            SELECT user_id, COUNT(*) as today_count
                            FROM sessions WHERE created_at::date = %s AND is_deleted = 0
                            GROUP BY user_id
                        ) t ON u.id = t.user_id
                        LEFT JOIN (
                            SELECT user_id, COUNT(*) as month_count
                            FROM sessions WHERE created_at >= %s AND is_deleted = 0
                            GROUP BY user_id
                        ) m ON u.id = m.user_id
                        LEFT JOIN (
                            SELECT user_id, COUNT(*) as total_count, MAX(created_at) as last_active
                            FROM sessions WHERE is_deleted = 0
                            GROUP BY user_id
                        ) a ON u.id = a.user_id
                        LEFT JOIN (
                            SELECT created_by, COUNT(*) as agent_count
                            FROM agent_profiles WHERE is_active = true
                            GROUP BY created_by
                        ) ag ON u.id = ag.created_by
                        ORDER BY COALESCE(a.last_active, '1970-01-01') DESC
                    """, (today, month_start))
                    user_stats = [dict(row) for row in cursor.fetchall()]

                    # 今日消息数
                    cursor.execute(
                        "SELECT COUNT(*) as cnt FROM messages WHERE created_at::date = %s AND is_deleted = 0",
                        (today,)
                    )
                    today_messages = cursor.fetchone()['cnt']

                    # 总用户数
                    cursor.execute("SELECT COUNT(*) as cnt FROM users WHERE is_active = true")
                    total_users = cursor.fetchone()['cnt']

                    # 智能体使用排行
                    cursor.execute("""
                        SELECT ap.id, ap.name, ap.icon,
                            COALESCE(t.today_count, 0) as today_count,
                            COALESCE(m.month_count, 0) as month_count,
                            COALESCE(a.total_count, 0) as total_count,
                            COALESCE(uc.user_count, 0) as user_count,
                            a.last_used
                        FROM agent_profiles ap
                        LEFT JOIN (
                            SELECT agent_profile_id, COUNT(*) as today_count
                            FROM sessions WHERE created_at::date = %s AND is_deleted = 0
                            GROUP BY agent_profile_id
                        ) t ON ap.id = t.agent_profile_id
                        LEFT JOIN (
                            SELECT agent_profile_id, COUNT(*) as month_count
                            FROM sessions WHERE created_at >= %s AND is_deleted = 0
                            GROUP BY agent_profile_id
                        ) m ON ap.id = m.agent_profile_id
                        LEFT JOIN (
                            SELECT agent_profile_id, COUNT(*) as total_count, MAX(created_at) as last_used
                            FROM sessions WHERE is_deleted = 0
                            GROUP BY agent_profile_id
                        ) a ON ap.id = a.agent_profile_id
                        LEFT JOIN (
                            SELECT agent_profile_id, COUNT(DISTINCT user_id) as user_count
                            FROM sessions WHERE is_deleted = 0
                            GROUP BY agent_profile_id
                        ) uc ON ap.id = uc.agent_profile_id
                        WHERE ap.is_active = true
                        ORDER BY COALESCE(a.total_count, 0) DESC
                    """, (today, month_start))
                    agent_stats = [dict(row) for row in cursor.fetchall()]

                    return {
                        "today_conversations": today_conversations,
                        "month_conversations": month_conversations,
                        "total_conversations": total_conversations,
                        "today_active_users": today_active_users,
                        "today_messages": today_messages,
                        "total_users": total_users,
                        "total_likes": total_likes,
                        "total_dislikes": total_dislikes,
                        "approval_rate": approval_rate,
                        "user_stats": user_stats,
                        "agent_stats": agent_stats,
                        "recent_dislikes": recent_dislikes
                    }
        except Exception as e:
            self.logger.error(f"获取监控概览失败: {e}")
            return {}

    def get_monitor_conversations(self, user_id: int = None, agent_id: int = None,
                                   date_from: str = None, date_to: str = None,
                                   page: int = 1, page_size: int = 20) -> Dict:
        """获取监控对话列表（分页）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    conditions = ["s.is_deleted = 0"]
                    params = []

                    if user_id:
                        conditions.append("s.user_id = %s")
                        params.append(user_id)
                    if agent_id:
                        conditions.append("s.agent_profile_id = %s")
                        params.append(agent_id)
                    if date_from:
                        conditions.append("s.created_at >= %s")
                        params.append(date_from)
                    if date_to:
                        conditions.append("s.created_at <= %s")
                        params.append(date_to + ' 23:59:59')

                    where_clause = " AND ".join(conditions)

                    # 总数
                    cursor.execute(f"SELECT COUNT(*) as cnt FROM sessions s WHERE {where_clause}", params)
                    total = cursor.fetchone()['cnt']

                    # 分页数据
                    offset = (page - 1) * page_size
                    cursor.execute(f"""
                        SELECT s.id, s.title, s.created_at, s.user_id,
                               u.username, u.full_name,
                               ap.name as agent_name,
                               (SELECT COUNT(*) FROM messages WHERE conversation_id = s.id AND is_deleted = 0) as message_count,
                               COALESCE(fb.like_count, 0) as like_count,
                               COALESCE(fb.dislike_count, 0) as dislike_count
                        FROM sessions s
                        JOIN users u ON s.user_id = u.id
                        LEFT JOIN agent_profiles ap ON s.agent_profile_id = ap.id
                        LEFT JOIN (
                            SELECT conversation_id,
                                   SUM(CASE WHEN feedback_type = 1 THEN 1 ELSE 0 END) as like_count,
                                   SUM(CASE WHEN feedback_type = -1 THEN 1 ELSE 0 END) as dislike_count
                            FROM message_feedback GROUP BY conversation_id
                        ) fb ON s.id = fb.conversation_id
                        WHERE {where_clause}
                        ORDER BY s.created_at DESC
                        LIMIT %s OFFSET %s
                    """, params + [page_size, offset])
                    conversations = [dict(row) for row in cursor.fetchall()]

                    return {
                        "total": total,
                        "page": page,
                        "page_size": page_size,
                        "conversations": conversations
                    }
        except Exception as e:
            self.logger.error(f"获取监控对话列表失败: {e}")
            return {"total": 0, "page": page, "page_size": page_size, "conversations": []}

    def get_monitor_conversation_detail(self, conversation_id: int) -> Optional[Dict]:
        """获取单个对话的完整内容（含反馈）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # 会话信息
                    cursor.execute("""
                        SELECT s.id, s.title, s.created_at, s.user_id,
                               u.username, u.full_name,
                               ap.name as agent_name
                        FROM sessions s
                        JOIN users u ON s.user_id = u.id
                        LEFT JOIN agent_profiles ap ON s.agent_profile_id = ap.id
                        WHERE s.id = %s
                    """, (conversation_id,))
                    session_info = cursor.fetchone()
                    if not session_info:
                        return None

                    # 消息列表（含反馈）
                    cursor.execute("""
                        SELECT m.id, m.user_message, m.assistant_message, m.created_at,
                               mf.feedback_type, mf.feedback_text
                        FROM messages m
                        LEFT JOIN message_feedback mf ON m.id = mf.message_id
                        WHERE m.conversation_id = %s AND m.is_deleted = 0
                        ORDER BY m.created_at
                    """, (conversation_id,))
                    messages = [dict(row) for row in cursor.fetchall()]

                    result = dict(session_info)
                    result['messages'] = messages
                    return result
        except Exception as e:
            self.logger.error(f"获取对话详情失败: {e}")
            return None
