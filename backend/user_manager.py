"""
用户与用户组管理模块
负责用户组 CRUD 及用户增强操作（编辑、启用/禁用、重置密码）
"""
from typing import Optional, List, Dict, Any
import logging


class UserManager:
    """用户与用户组管理器"""

    def __init__(self, db_config: Dict[str, str]):
        self.db_config = db_config
        self.logger = logging.getLogger(__name__)
        self.ensure_tables()

    def get_connection(self):
        from db_utils import connect
        try:
            connection = connect(self.db_config)
            return connection
        except Exception as e:
            self.logger.error(f"数据库连接失败: {e}")
            raise

    # ========== 建表 / 迁移 ==========

    def ensure_tables(self):
        """确保 user_groups 表存在，并为 users 表添加 group_id 列"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 创建用户组表
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS user_groups (
                            id              INT AUTO_INCREMENT PRIMARY KEY,
                            name            VARCHAR(100) NOT NULL UNIQUE,
                            description     TEXT,
                            daily_chat_limit INT DEFAULT 50,
                            is_active       TINYINT(1) DEFAULT 1,
                            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                    """)
                    # 为 users 表添加 group_id 列（如果不存在）
                    cursor.execute("""
                        SELECT column_name FROM information_schema.columns
                        WHERE table_name = 'users' AND column_name = 'group_id'
                    """)
                    if not cursor.fetchone():
                        cursor.execute("""
                            ALTER TABLE users
                            ADD COLUMN group_id INT NULL
                        """)
                    # 创建用户 MCP 权限关联表
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS user_mcp_permissions (
                            user_id       INT NOT NULL,
                            mcp_server_id INT NOT NULL,
                            created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            PRIMARY KEY (user_id, mcp_server_id)
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                    """)
                conn.commit()
                self.logger.info("user_groups 表、users.group_id 列及 user_mcp_permissions 表已就绪")
        except Exception as e:
            self.logger.error(f"创建 user_groups 表失败: {e}")

    # ========== 工具方法 ==========

    def _row_to_dict(self, row, cursor) -> Dict[str, Any]:
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))

    # ========== 用户组 CRUD ==========

    def get_all_groups(self) -> List[Dict[str, Any]]:
        """获取所有用户组（含成员数）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT g.id, g.name, g.description, g.daily_chat_limit,
                               g.is_active, g.created_at,
                               COUNT(u.id) AS member_count
                        FROM user_groups g
                        LEFT JOIN users u ON u.group_id = g.id
                        GROUP BY g.id
                        ORDER BY g.created_at DESC
                    """)
                    rows = cursor.fetchall()
                    return [self._row_to_dict(row, cursor) for row in rows]
        except Exception as e:
            self.logger.error(f"获取用户组列表失败: {e}")
            return []

    def create_group(self, name: str, description: str = '',
                     daily_chat_limit: int = 50) -> Optional[Dict[str, Any]]:
        """创建用户组"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO user_groups (name, description, daily_chat_limit)
                        VALUES (%s, %s, %s)
                        RETURNING id, name, description, daily_chat_limit, is_active, created_at
                    """, (name, description, daily_chat_limit))
                    row = cursor.fetchone()
                    conn.commit()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            self.logger.error(f"创建用户组失败: {e}")
            return None

    def update_group(self, group_id: int, **kwargs) -> Optional[Dict[str, Any]]:
        """更新用户组，支持部分更新"""
        allowed_fields = {'name', 'description', 'daily_chat_limit', 'is_active'}
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}

        if not updates:
            return self.get_group_by_id(group_id)

        try:
            set_parts = []
            params = []
            for field, value in updates.items():
                set_parts.append(f"{field} = %s")
                params.append(value)
            params.append(group_id)

            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(f"""
                        UPDATE user_groups
                        SET {', '.join(set_parts)}
                        WHERE id = %s
                        RETURNING id, name, description, daily_chat_limit, is_active, created_at
                    """, params)
                    row = cursor.fetchone()
                    conn.commit()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            self.logger.error(f"更新用户组失败: {e}")
            return None

    def delete_group(self, group_id: int) -> Dict[str, Any]:
        """删除用户组（仅允许删除无成员的组）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 检查是否有成员
                    cursor.execute(
                        "SELECT COUNT(*) FROM users WHERE group_id = %s", (group_id,)
                    )
                    count = cursor.fetchone()[0]
                    if count > 0:
                        return {"success": False, "message": f"该用户组还有 {count} 个成员，无法删除"}

                    cursor.execute("DELETE FROM user_groups WHERE id = %s", (group_id,))
                    conn.commit()
                    if cursor.rowcount > 0:
                        return {"success": True, "message": "用户组已删除"}
                    return {"success": False, "message": "用户组不存在"}
        except Exception as e:
            self.logger.error(f"删除用户组失败: {e}")
            return {"success": False, "message": f"删除失败: {e}"}

    def assign_users_to_group(self, group_id: int, user_ids: List[int]) -> bool:
        """将指定用户分配到用户组（先清除该组原有成员，再设置新成员）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 先将该组现有成员的 group_id 清空
                    cursor.execute(
                        "UPDATE users SET group_id = NULL WHERE group_id = %s",
                        (group_id,)
                    )
                    # 再将指定用户分配到该组
                    if user_ids:
                        cursor.execute(
                            "UPDATE users SET group_id = %s WHERE id = ANY(%s)",
                            (group_id, user_ids)
                        )
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"分配用户到组失败: {e}")
            return False

    def get_group_member_ids(self, group_id: int) -> List[int]:
        """获取用户组的成员ID列表"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT id FROM users WHERE group_id = %s ORDER BY id",
                        (group_id,)
                    )
                    return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"获取组成员失败: {e}")
            return []

    def get_group_by_id(self, group_id: int) -> Optional[Dict[str, Any]]:
        """根据 ID 获取用户组"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, name, description, daily_chat_limit, is_active, created_at
                        FROM user_groups WHERE id = %s
                    """, (group_id,))
                    row = cursor.fetchone()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            self.logger.error(f"获取用户组失败: {e}")
            return None

    # ========== 用户增强 CRUD ==========

    def get_all_users(self) -> List[Dict[str, Any]]:
        """获取所有用户（JOIN 用户组返回 group_name）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT u.id, u.username, u.full_name, u.role,
                               u.daily_chat_limit, u.is_active, u.created_at,
                               u.group_id, g.name AS group_name
                        FROM users u
                        LEFT JOIN user_groups g ON u.group_id = g.id
                        ORDER BY u.created_at DESC
                    """)
                    rows = cursor.fetchall()
                    return [self._row_to_dict(row, cursor) for row in rows]
        except Exception as e:
            self.logger.error(f"获取用户列表失败: {e}")
            return []

    def create_user(self, username: str, password: str, full_name: str = '',
                    role: str = 'user', daily_chat_limit: int = 50,
                    is_active: bool = True, group_id: int = None) -> Optional[Dict[str, Any]]:
        """创建用户"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 检查用户名是否已存在
                    cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
                    if cursor.fetchone():
                        return None  # 用户名已存在

                    cursor.execute("""
                        INSERT INTO users (username, password, full_name, role,
                                           daily_chat_limit, is_active, group_id)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING id, username, full_name, role, daily_chat_limit, is_active, group_id
                    """, (username, password, full_name, role, daily_chat_limit, is_active, group_id))
                    row = cursor.fetchone()
                    conn.commit()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            self.logger.error(f"创建用户失败: {e}")
            return None

    def update_user(self, user_id: int, **kwargs) -> Optional[Dict[str, Any]]:
        """更新用户信息，支持部分更新"""
        allowed_fields = {'full_name', 'role', 'daily_chat_limit', 'is_active', 'group_id'}
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}

        if not updates:
            return None

        try:
            set_parts = []
            params = []
            for field, value in updates.items():
                set_parts.append(f"{field} = %s")
                params.append(value)
            params.append(user_id)

            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(f"""
                        UPDATE users
                        SET {', '.join(set_parts)}
                        WHERE id = %s
                        RETURNING id, username, full_name, role, daily_chat_limit, is_active, group_id
                    """, params)
                    row = cursor.fetchone()
                    conn.commit()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            self.logger.error(f"更新用户失败: {e}")
            return None

    def toggle_user_active(self, user_id: int, is_active: bool) -> bool:
        """切换用户启用/禁用状态"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "UPDATE users SET is_active = %s WHERE id = %s",
                        (is_active, user_id)
                    )
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"切换用户状态失败: {e}")
            return False

    def reset_password(self, user_id: int, new_password: str) -> bool:
        """重置用户密码"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "UPDATE users SET password = %s WHERE id = %s",
                        (new_password, user_id)
                    )
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"重置密码失败: {e}")
            return False

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """根据用户ID获取用户信息（含用户组信息）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT u.id, u.username, u.full_name, u.role,
                               u.daily_chat_limit, u.is_active,
                               u.group_id, g.name AS group_name
                        FROM users u
                        LEFT JOIN user_groups g ON u.group_id = g.id
                        WHERE u.id = %s
                    """, (user_id,))
                    row = cursor.fetchone()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            self.logger.error(f"获取用户信息失败: {e}")
            return None

    def get_effective_daily_limit(self, user_id: int) -> int:
        """获取用户的有效日限额（用户 > 组 > 默认50）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT u.daily_chat_limit, g.daily_chat_limit AS group_limit
                        FROM users u
                        LEFT JOIN user_groups g ON u.group_id = g.id
                        WHERE u.id = %s
                    """, (user_id,))
                    row = cursor.fetchone()
                    if not row:
                        return 50
                    user_limit, group_limit = row
                    if user_limit is not None:
                        return user_limit
                    if group_limit is not None:
                        return group_limit
                    return 50
        except Exception as e:
            self.logger.error(f"获取有效日限额失败: {e}")
            return 50

    # ========== 用户 MCP 权限管理 ==========

    def get_user_mcp_server_ids(self, user_id: int) -> List[int]:
        """获取用户已分配的 mcp_server_id 列表"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT mcp_server_id FROM user_mcp_permissions WHERE user_id = %s ORDER BY mcp_server_id",
                        (user_id,)
                    )
                    return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"获取用户 MCP 权限失败: {e}")
            return []

    def set_user_mcp_permissions(self, user_id: int, mcp_server_ids: List[int]) -> bool:
        """全量替换用户的 MCP 服务器权限"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM user_mcp_permissions WHERE user_id = %s",
                        (user_id,)
                    )
                    for sid in mcp_server_ids:
                        cursor.execute(
                            "INSERT INTO user_mcp_permissions (user_id, mcp_server_id) VALUES (%s, %s)",
                            (user_id, sid)
                        )
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"设置用户 MCP 权限失败: {e}")
            return False

    def get_user_permitted_mcp_servers(self, user_id: int) -> List[Dict[str, Any]]:
        """获取用户被允许使用的活跃 MCP 服务器列表。
        合并 user_mcp_permissions（用户直接授权）和 mcp_server_group_permissions（用户所在组的授权）。
        无任何权限记录时返回空列表。
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 获取用户的 group_id
                    cursor.execute("SELECT group_id FROM users WHERE id = %s", (user_id,))
                    user_row = cursor.fetchone()
                    user_group_id = user_row[0] if user_row else None

                    # 合并用户直接授权 + 用户组授权
                    params = [user_id]
                    group_clause = ""
                    if user_group_id:
                        group_clause = """
                            OR m.id IN (
                                SELECT mcp_server_id FROM mcp_server_group_permissions WHERE group_id = %s
                            )
                        """
                        params.append(user_group_id)
                    cursor.execute(f"""
                        SELECT DISTINCT m.id, m.name, m.url, m.transport, m.description, m.is_active, m.created_at
                        FROM mcp_servers m
                        WHERE m.is_active = TRUE AND (
                            m.id IN (
                                SELECT mcp_server_id FROM user_mcp_permissions WHERE user_id = %s
                            )
                            {group_clause}
                        )
                        ORDER BY m.id
                    """, params)
                    rows = cursor.fetchall()
                    return [self._row_to_dict(row, cursor) for row in rows]
        except Exception as e:
            self.logger.error(f"获取用户允许的 MCP 服务器失败: {e}")
            return []

    # ========== 用户智能体权限管理 ==========

    def get_user_permitted_agent_profiles(self, user_id: int) -> List[Dict[str, Any]]:
        """获取用户被允许使用的活跃智能体列表。
        合并：用户直接授权 + 用户组授权 + 用户自己创建的。
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 获取用户的 group_id
                    cursor.execute("SELECT group_id FROM users WHERE id = %s", (user_id,))
                    user_row = cursor.fetchone()
                    user_group_id = user_row[0] if user_row else None

                    # 构建查询
                    params = [user_id]
                    group_clause = ""
                    if user_group_id:
                        group_clause = """
                            OR ap.id IN (
                                SELECT agent_profile_id FROM agent_profile_group_permissions WHERE group_id = %s
                            )
                        """
                        params.append(user_group_id)
                    params.append(user_id)

                    cursor.execute(f"""
                        SELECT DISTINCT ap.id, ap.name, ap.description, ap.icon,
                               ap.is_default, ap.is_active, ap.created_by, ap.status,
                               ap.system_prompt, ap.created_at
                        FROM agent_profiles ap
                        WHERE ap.is_active = TRUE AND (
                            ap.id IN (
                                SELECT agent_profile_id FROM user_agent_profile_permissions WHERE user_id = %s
                            )
                            {group_clause}
                            OR ap.created_by = %s
                        )
                        ORDER BY ap.is_default DESC, ap.created_at ASC
                    """, params)
                    rows = cursor.fetchall()
                    return [self._row_to_dict(row, cursor) for row in rows]
        except Exception as e:
            self.logger.error(f"获取用户允许的智能体列表失败: {e}")
            return []
