"""
MCP 服务器管理模块
负责 MCP 服务器配置的数据库操作（CRUD）
"""
from typing import Optional, List, Dict, Any
import logging


class McpServerManager:
    """MCP 服务器管理器"""

    def __init__(self, db_config: Dict[str, str]):
        self.db_config = db_config
        self.logger = logging.getLogger(__name__)
        self.ensure_table()

    def get_connection(self):
        """获取数据库连接"""
        from db_utils import connect
        try:
            connection = connect(self.db_config)
            return connection
        except Exception as e:
            self.logger.error(f"数据库连接失败: {e}")
            raise

    def ensure_table(self):
        """确保 mcp_servers 表存在"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS mcp_servers (
                            id          SERIAL PRIMARY KEY,
                            name        VARCHAR(255) NOT NULL UNIQUE,
                            url         VARCHAR(1024) NOT NULL,
                            transport   VARCHAR(50) NOT NULL DEFAULT 'streamable_http',
                            description TEXT,
                            is_active   BOOLEAN NOT NULL DEFAULT TRUE,
                            created_by  INTEGER,
                            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    cursor.execute("ALTER TABLE mcp_servers ADD COLUMN IF NOT EXISTS tool_descriptions TEXT")
                conn.commit()
                self.logger.info("mcp_servers 表已就绪")
        except Exception as e:
            self.logger.error(f"创建 mcp_servers 表失败: {e}")

    def ensure_group_permissions_table(self):
        """确保 mcp_server_group_permissions 表存在（需在 user_groups 表创建后调用）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS mcp_server_group_permissions (
                            mcp_server_id INTEGER NOT NULL REFERENCES mcp_servers(id) ON DELETE CASCADE,
                            group_id      INTEGER NOT NULL REFERENCES user_groups(id) ON DELETE CASCADE,
                            created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            PRIMARY KEY (mcp_server_id, group_id)
                        )
                    """)
                conn.commit()
                self.logger.info("mcp_server_group_permissions 表已就绪")
        except Exception as e:
            self.logger.error(f"创建 mcp_server_group_permissions 表失败: {e}")

    # ========== 查询 ==========

    def _row_to_dict(self, row, cursor) -> Dict[str, Any]:
        """将数据库行转为字典"""
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))

    def get_all_mcp_servers(self) -> List[Dict[str, Any]]:
        """获取所有 MCP 服务器"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, name, url, transport, description, is_active,
                               created_by, created_at, updated_at, tool_descriptions
                        FROM mcp_servers
                        ORDER BY created_at DESC
                    """)
                    rows = cursor.fetchall()
                    return [self._row_to_dict(row, cursor) for row in rows]
        except Exception as e:
            self.logger.error(f"获取所有 MCP 服务器失败: {e}")
            return []

    def get_active_mcp_servers(self) -> List[Dict[str, Any]]:
        """获取所有启用的 MCP 服务器"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, name, url, transport, description, is_active,
                               created_by, created_at, updated_at, tool_descriptions
                        FROM mcp_servers
                        WHERE is_active = TRUE
                        ORDER BY created_at ASC
                    """)
                    rows = cursor.fetchall()
                    return [self._row_to_dict(row, cursor) for row in rows]
        except Exception as e:
            self.logger.error(f"获取启用的 MCP 服务器失败: {e}")
            return []

    def get_mcp_server_by_id(self, server_id: int) -> Optional[Dict[str, Any]]:
        """根据 ID 获取 MCP 服务器"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, name, url, transport, description, is_active,
                               created_by, created_at, updated_at, tool_descriptions
                        FROM mcp_servers
                        WHERE id = %s
                    """, (server_id,))
                    row = cursor.fetchone()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            self.logger.error(f"获取 MCP 服务器失败: {e}")
            return None

    # ========== 创建 ==========

    def create_mcp_server(self, name: str, url: str, transport: str = 'streamable_http',
                          description: str = '', created_by: int = None) -> Optional[Dict[str, Any]]:
        """创建 MCP 服务器"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO mcp_servers (name, url, transport, description, created_by)
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING id, name, url, transport, description, is_active,
                                  created_by, created_at, updated_at, tool_descriptions
                    """, (name, url, transport, description, created_by))
                    row = cursor.fetchone()
                    conn.commit()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            import traceback
            print(f"创建 MCP 服务器失败: {e}")
            traceback.print_exc()
            return None

    # ========== 更新 ==========

    def update_mcp_server(self, server_id: int, **kwargs) -> Optional[Dict[str, Any]]:
        """更新 MCP 服务器，支持部分更新"""
        allowed_fields = {'name', 'url', 'transport', 'description', 'is_active', 'tool_descriptions'}
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}

        if not updates:
            return self.get_mcp_server_by_id(server_id)

        try:
            set_parts = []
            params = []
            for field, value in updates.items():
                set_parts.append(f"{field} = %s")
                params.append(value)
            set_parts.append("updated_at = CURRENT_TIMESTAMP")
            params.append(server_id)

            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(f"""
                        UPDATE mcp_servers
                        SET {', '.join(set_parts)}
                        WHERE id = %s
                        RETURNING id, name, url, transport, description, is_active,
                                  created_by, created_at, updated_at, tool_descriptions
                    """, params)
                    row = cursor.fetchone()
                    conn.commit()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            self.logger.error(f"更新 MCP 服务器失败: {e}")
            return None

    # ========== 工具描述 ==========

    def update_tool_descriptions(self, server_id: int, tool_descriptions_json: str) -> bool:
        """更新 MCP 服务器的工具自定义描述"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        UPDATE mcp_servers
                        SET tool_descriptions = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                    """, (tool_descriptions_json, server_id))
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"更新工具描述失败: {e}")
            return False

    # ========== 删除 ==========

    def delete_mcp_server(self, server_id: int) -> bool:
        """删除 MCP 服务器"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("DELETE FROM mcp_servers WHERE id = %s", (server_id,))
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"删除 MCP 服务器失败: {e}")
            return False

    # ========== 启用/停用 ==========

    def toggle_mcp_server_active(self, server_id: int, is_active: bool) -> bool:
        """切换 MCP 服务器启用/停用状态"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        UPDATE mcp_servers
                        SET is_active = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                    """, (is_active, server_id))
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"切换 MCP 服务器状态失败: {e}")
            return False

    # ========== MCP 服务侧权限管理 ==========

    def get_mcp_server_permitted_user_ids(self, server_id: int) -> List[int]:
        """获取该 MCP 服务已分配的用户 ID 列表"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT user_id FROM user_mcp_permissions WHERE mcp_server_id = %s ORDER BY user_id",
                        (server_id,)
                    )
                    return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"获取 MCP 服务用户权限失败: {e}")
            return []

    def get_mcp_server_permitted_group_ids(self, server_id: int) -> List[int]:
        """获取该 MCP 服务已分配的用户组 ID 列表"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT group_id FROM mcp_server_group_permissions WHERE mcp_server_id = %s ORDER BY group_id",
                        (server_id,)
                    )
                    return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"获取 MCP 服务用户组权限失败: {e}")
            return []

    def set_mcp_server_permissions(self, server_id: int, user_ids: List[int], group_ids: List[int]) -> bool:
        """全量替换该 MCP 的用户+用户组权限"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 清除旧的用户权限
                    cursor.execute(
                        "DELETE FROM user_mcp_permissions WHERE mcp_server_id = %s",
                        (server_id,)
                    )
                    # 清除旧的用户组权限
                    cursor.execute(
                        "DELETE FROM mcp_server_group_permissions WHERE mcp_server_id = %s",
                        (server_id,)
                    )
                    # 插入新的用户权限
                    for uid in user_ids:
                        cursor.execute(
                            "INSERT INTO user_mcp_permissions (user_id, mcp_server_id) VALUES (%s, %s)",
                            (uid, server_id)
                        )
                    # 插入新的用户组权限
                    for gid in group_ids:
                        cursor.execute(
                            "INSERT INTO mcp_server_group_permissions (mcp_server_id, group_id) VALUES (%s, %s)",
                            (server_id, gid)
                        )
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"设置 MCP 服务权限失败: {e}")
            return False
