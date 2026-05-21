"""
智能体配置管理模块
负责 agent_profiles 和 agent_profile_mcp_servers 表的数据库操作
"""
from typing import Optional, List, Dict, Any
import logging
import json


class AgentProfileManager:
    """智能体配置管理器"""

    def __init__(self, db_config: Dict[str, str]):
        self.db_config = db_config
        self.logger = logging.getLogger(__name__)
        self.ensure_tables()

    def get_connection(self):
        """获取数据库连接"""
        from db_utils import connect
        try:
            connection = connect(self.db_config)
            return connection
        except Exception as e:
            self.logger.error(f"数据库连接失败: {e}")
            raise

    def ensure_tables(self):
        """确保相关表存在"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 智能体配置表
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS agent_profiles (
                            id          SERIAL PRIMARY KEY,
                            name        VARCHAR(255) NOT NULL,
                            description TEXT,
                            icon        VARCHAR(32) DEFAULT '🤖',
                            prompt_id   INTEGER,
                            is_default  BOOLEAN NOT NULL DEFAULT FALSE,
                            is_active   BOOLEAN NOT NULL DEFAULT TRUE,
                            created_by  INTEGER,
                            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    # 给已有表加 icon 列（如果不存在）
                    cursor.execute("""
                        DO $$
                        BEGIN
                            IF NOT EXISTS (
                                SELECT 1 FROM information_schema.columns
                                WHERE table_name = 'agent_profiles' AND column_name = 'icon'
                            ) THEN
                                ALTER TABLE agent_profiles ADD COLUMN icon VARCHAR(32) DEFAULT '🤖';
                            END IF;
                        END $$;
                    """)
                    # 智能体-MCP 关联表
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS agent_profile_mcp_servers (
                            agent_profile_id  INTEGER NOT NULL,
                            mcp_server_id     INTEGER NOT NULL,
                            PRIMARY KEY (agent_profile_id, mcp_server_id)
                        )
                    """)
                    # 给 agent_profile_mcp_servers 加 enabled_tools 列（如果不存在）
                    cursor.execute("""
                        DO $$
                        BEGIN
                            IF NOT EXISTS (
                                SELECT 1 FROM information_schema.columns
                                WHERE table_name = 'agent_profile_mcp_servers' AND column_name = 'enabled_tools'
                            ) THEN
                                ALTER TABLE agent_profile_mcp_servers ADD COLUMN enabled_tools TEXT;
                            END IF;
                        END $$;
                    """)
                    # 给 agent_profiles 加 system_prompt 列（如果不存在）
                    cursor.execute("""
                        DO $$
                        BEGIN
                            IF NOT EXISTS (
                                SELECT 1 FROM information_schema.columns
                                WHERE table_name = 'agent_profiles' AND column_name = 'system_prompt'
                            ) THEN
                                ALTER TABLE agent_profiles ADD COLUMN system_prompt TEXT;
                            END IF;
                        END $$;
                    """)

                    # 迁移旧数据：从 agent_profile_prompts 关联表拼接内容到 system_prompt
                    # （仅当旧表存在时执行，全新部署不需要）
                    cursor.execute("""
                        DO $$
                        BEGIN
                            IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'agent_profile_prompts') THEN
                                UPDATE agent_profiles ap
                                SET system_prompt = (
                                    SELECT string_agg(p.content, E'\n\n')
                                    FROM agent_profile_prompts app2
                                    JOIN prompts p ON app2.prompt_id = p.id
                                    WHERE app2.agent_profile_id = ap.id
                                )
                                WHERE ap.system_prompt IS NULL
                                  AND EXISTS (SELECT 1 FROM agent_profile_prompts WHERE agent_profile_id = ap.id);
                            END IF;
                        END $$;
                    """)

                    # 旧 prompt_id 方式也迁移（仅当 prompts 表存在时）
                    cursor.execute("""
                        DO $$
                        BEGIN
                            IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'prompts') THEN
                                UPDATE agent_profiles ap
                                SET system_prompt = (SELECT content FROM prompts WHERE id = ap.prompt_id)
                                WHERE ap.system_prompt IS NULL
                                  AND ap.prompt_id IS NOT NULL;
                            END IF;
                        END $$;
                    """)
                    # 智能体-技能 关联表
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS agent_profile_skills (
                            agent_profile_id  INTEGER NOT NULL,
                            skill_id          INTEGER NOT NULL,
                            PRIMARY KEY (agent_profile_id, skill_id)
                        )
                    """)
                    # 给 agent_profiles 表加 status 列（如果不存在）
                    cursor.execute("""
                        DO $$
                        BEGIN
                            IF NOT EXISTS (
                                SELECT 1 FROM information_schema.columns
                                WHERE table_name = 'agent_profiles' AND column_name = 'status'
                            ) THEN
                                ALTER TABLE agent_profiles ADD COLUMN status VARCHAR(20) DEFAULT 'draft';
                                UPDATE agent_profiles SET status = 'published' WHERE is_active = TRUE;
                            END IF;
                        END $$;
                    """)
                    # 智能体-用户权限关联表
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS user_agent_profile_permissions (
                            user_id           INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                            agent_profile_id  INTEGER NOT NULL REFERENCES agent_profiles(id) ON DELETE CASCADE,
                            created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            PRIMARY KEY (user_id, agent_profile_id)
                        )
                    """)
                    # 给 sessions 表加 agent_profile_id 字段（如果不存在）
                    cursor.execute("""
                        DO $$
                        BEGIN
                            IF NOT EXISTS (
                                SELECT 1 FROM information_schema.columns
                                WHERE table_name = 'sessions' AND column_name = 'agent_profile_id'
                            ) THEN
                                ALTER TABLE sessions ADD COLUMN agent_profile_id INTEGER;
                            END IF;
                        END $$;
                    """)
                conn.commit()
                self.logger.info("agent_profiles 相关表已就绪")
        except Exception as e:
            import traceback
            print(f"创建 agent_profiles 表失败: {e}")
            traceback.print_exc()

    def _row_to_dict(self, row, cursor) -> Dict[str, Any]:
        """将数据库行转为字典"""
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))

    def ensure_group_permissions_table(self):
        """创建依赖 user_groups 表的 agent_profile_group_permissions 表（需在 UserManager 之后调用）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS agent_profile_group_permissions (
                            agent_profile_id  INTEGER NOT NULL REFERENCES agent_profiles(id) ON DELETE CASCADE,
                            group_id          INTEGER NOT NULL REFERENCES user_groups(id) ON DELETE CASCADE,
                            created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            PRIMARY KEY (agent_profile_id, group_id)
                        )
                    """)
                conn.commit()
                self.logger.info("agent_profile_group_permissions 表已就绪")
        except Exception as e:
            self.logger.error(f"创建 agent_profile_group_permissions 表失败: {e}")

    @staticmethod
    def _parse_mcp_input(mcp_server_ids):
        """解析 mcp_server_ids 输入。

        格式: [{"id": 1, "enabled_tools": ["tool_a"]}, {"id": 2}]

        返回: [(server_id, enabled_tools_json_or_None), ...]
        """
        if not mcp_server_ids:
            return []
        result = []
        for item in mcp_server_ids:
            if isinstance(item, dict):
                sid = item.get('id')
                tools = item.get('enabled_tools')
                tools_json = json.dumps(tools) if tools is not None else None
                result.append((sid, tools_json))
        return result

    def _fetch_profile_mcp_servers(self, cursor, profile_id):
        """获取 profile 关联的 MCP 服务器（含 enabled_tools）"""
        cursor.execute("""
            SELECT ms.id, ms.name, ms.url, ms.transport, apms.enabled_tools
            FROM agent_profile_mcp_servers apms
            JOIN mcp_servers ms ON apms.mcp_server_id = ms.id
            WHERE apms.agent_profile_id = %s
        """, (profile_id,))
        servers = []
        for r in cursor.fetchall():
            d = self._row_to_dict(r, cursor)
            raw = d.pop('enabled_tools', None)
            d['enabled_tools'] = json.loads(raw) if raw else None
            servers.append(d)
        return servers

    def _insert_mcp_relations(self, cursor, profile_id, mcp_server_ids):
        """插入 MCP 关联"""
        parsed = self._parse_mcp_input(mcp_server_ids)
        for sid, tools_json in parsed:
            cursor.execute("""
                INSERT INTO agent_profile_mcp_servers (agent_profile_id, mcp_server_id, enabled_tools)
                VALUES (%s, %s, %s)
                ON CONFLICT (agent_profile_id, mcp_server_id)
                DO UPDATE SET enabled_tools = EXCLUDED.enabled_tools
            """, (profile_id, sid, tools_json))

    # ========== 查询 ==========

    def get_all_profiles(self) -> List[Dict[str, Any]]:
        """获取所有智能体配置（含关联的 MCP 服务器和技能）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT ap.id, ap.name, ap.description, ap.icon,
                               ap.is_default, ap.is_active, ap.created_by,
                               ap.created_at, ap.updated_at, ap.status,
                               ap.system_prompt
                        FROM agent_profiles ap
                        ORDER BY ap.is_default DESC, ap.created_at DESC
                    """)
                    profiles = [self._row_to_dict(row, cursor) for row in cursor.fetchall()]

                    for profile in profiles:
                        profile['mcp_servers'] = self._fetch_profile_mcp_servers(cursor, profile['id'])

                        cursor.execute("""
                            SELECT s.id, s.name, s.dir_path, s.description
                            FROM agent_profile_skills aps
                            JOIN skills s ON aps.skill_id = s.id
                            WHERE aps.agent_profile_id = %s
                        """, (profile['id'],))
                        profile['skills'] = [self._row_to_dict(r, cursor) for r in cursor.fetchall()]

                    return profiles
        except Exception as e:
            import traceback
            print(f"获取所有智能体配置失败: {e}")
            traceback.print_exc()
            return []

    def get_active_profiles(self) -> List[Dict[str, Any]]:
        """获取所有启用的智能体配置（用户可见）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT ap.id, ap.name, ap.description, ap.icon,
                               ap.is_default, ap.is_active, ap.created_by, ap.status,
                               ap.system_prompt
                        FROM agent_profiles ap
                        WHERE ap.is_active = TRUE
                          AND (ap.created_by IS NULL OR ap.status = 'published')
                        ORDER BY ap.is_default DESC, ap.created_at ASC
                    """)
                    profiles = [self._row_to_dict(row, cursor) for row in cursor.fetchall()]

                    for profile in profiles:
                        profile['mcp_servers'] = self._fetch_profile_mcp_servers(cursor, profile['id'])

                        cursor.execute("""
                            SELECT s.id, s.name, s.dir_path, s.description
                            FROM agent_profile_skills aps
                            JOIN skills s ON aps.skill_id = s.id
                            WHERE aps.agent_profile_id = %s
                        """, (profile['id'],))
                        profile['skills'] = [self._row_to_dict(r, cursor) for r in cursor.fetchall()]

                    return profiles
        except Exception as e:
            print(f"获取启用的智能体配置失败: {e}")
            return []

    def get_profile_by_id(self, profile_id: int) -> Optional[Dict[str, Any]]:
        """根据 ID 获取智能体配置"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT ap.id, ap.name, ap.description, ap.icon,
                               ap.is_default, ap.is_active, ap.created_by,
                               ap.created_at, ap.updated_at, ap.status,
                               ap.system_prompt
                        FROM agent_profiles ap
                        WHERE ap.id = %s
                    """, (profile_id,))
                    row = cursor.fetchone()
                    if not row:
                        return None
                    profile = self._row_to_dict(row, cursor)

                    profile['mcp_servers'] = self._fetch_profile_mcp_servers(cursor, profile_id)

                    cursor.execute("""
                        SELECT s.id, s.name, s.dir_path, s.description
                        FROM agent_profile_skills aps
                        JOIN skills s ON aps.skill_id = s.id
                        WHERE aps.agent_profile_id = %s
                    """, (profile_id,))
                    profile['skills'] = [self._row_to_dict(r, cursor) for r in cursor.fetchall()]

                    return profile
        except Exception as e:
            print(f"获取智能体配置失败: {e}")
            return None

    def get_default_profile(self) -> Optional[Dict[str, Any]]:
        """获取默认智能体配置"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id FROM agent_profiles
                        WHERE is_default = TRUE AND is_active = TRUE
                        LIMIT 1
                    """)
                    row = cursor.fetchone()
                    if row:
                        return self.get_profile_by_id(row[0])
                    return None
        except Exception as e:
            print(f"获取默认智能体配置失败: {e}")
            return None

    # ========== 创建 ==========

    def create_profile(self, name: str, description: str = '',
                       icon: str = '🤖', system_prompt: str = None,
                       mcp_server_ids: List[int] = None,
                       skill_ids: List[int] = None,
                       created_by: int = None) -> Optional[Dict[str, Any]]:
        """创建智能体配置"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO agent_profiles (name, description, icon, system_prompt, created_by)
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING id
                    """, (name, description, icon, system_prompt, created_by))
                    row = cursor.fetchone()
                    profile_id = row[0]

                    # 插入 MCP 关联
                    if mcp_server_ids:
                        self._insert_mcp_relations(cursor, profile_id, mcp_server_ids)

                    # 插入技能关联
                    if skill_ids:
                        for sid in skill_ids:
                            cursor.execute("""
                                INSERT INTO agent_profile_skills (agent_profile_id, skill_id)
                                VALUES (%s, %s)
                                ON CONFLICT DO NOTHING
                            """, (profile_id, sid))

                    # 创建者自动获得该智能体权限
                    if created_by:
                        cursor.execute("""
                            INSERT INTO user_agent_profile_permissions (user_id, agent_profile_id)
                            VALUES (%s, %s) ON CONFLICT DO NOTHING
                        """, (created_by, profile_id))

                    conn.commit()
                    return self.get_profile_by_id(profile_id)
        except Exception as e:
            import traceback
            print(f"创建智能体配置失败: {e}")
            traceback.print_exc()
            return None

    # ========== 更新 ==========

    def update_profile(self, profile_id: int, **kwargs) -> Optional[Dict[str, Any]]:
        """更新智能体配置"""
        allowed_fields = {'name', 'description', 'icon', 'system_prompt', 'is_active', 'status'}
        updates = {}
        for k, v in kwargs.items():
            if k in allowed_fields:
                updates[k] = v

        mcp_server_ids = kwargs.get('mcp_servers') or kwargs.get('mcp_server_ids')
        skill_ids = kwargs.get('skill_ids')

        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    if updates:
                        set_parts = []
                        params = []
                        for field, value in updates.items():
                            set_parts.append(f"{field} = %s")
                            params.append(value)
                        set_parts.append("updated_at = CURRENT_TIMESTAMP")
                        params.append(profile_id)

                        cursor.execute(f"""
                            UPDATE agent_profiles
                            SET {', '.join(set_parts)}
                            WHERE id = %s
                        """, params)

                    # 更新 MCP 关联（如果提供了）
                    if mcp_server_ids is not None:
                        cursor.execute(
                            "DELETE FROM agent_profile_mcp_servers WHERE agent_profile_id = %s",
                            (profile_id,)
                        )
                        self._insert_mcp_relations(cursor, profile_id, mcp_server_ids)

                    # 更新技能关联（如果提供了）
                    if skill_ids is not None:
                        cursor.execute(
                            "DELETE FROM agent_profile_skills WHERE agent_profile_id = %s",
                            (profile_id,)
                        )
                        for sid in skill_ids:
                            cursor.execute("""
                                INSERT INTO agent_profile_skills (agent_profile_id, skill_id)
                                VALUES (%s, %s)
                                ON CONFLICT DO NOTHING
                            """, (profile_id, sid))

                    conn.commit()
                    return self.get_profile_by_id(profile_id)
        except Exception as e:
            import traceback
            print(f"更新智能体配置失败: {e}")
            traceback.print_exc()
            return None

    # ========== 删除 ==========

    def delete_profile(self, profile_id: int) -> bool:
        """删除智能体配置"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 先删除关联
                    cursor.execute(
                        "DELETE FROM agent_profile_mcp_servers WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    cursor.execute(
                        "DELETE FROM agent_profile_skills WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    cursor.execute(
                        "DELETE FROM user_agent_profile_permissions WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    cursor.execute(
                        "DELETE FROM agent_profile_group_permissions WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    cursor.execute(
                        "DELETE FROM agent_profiles WHERE id = %s",
                        (profile_id,)
                    )
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            print(f"删除智能体配置失败: {e}")
            return False

    # ========== 状态切换 ==========

    def toggle_active(self, profile_id: int, is_active: bool) -> bool:
        """切换启用/停用"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        UPDATE agent_profiles
                        SET is_active = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                    """, (is_active, profile_id))
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            print(f"切换智能体状态失败: {e}")
            return False

    # ========== 用户自建智能体 ==========

    def get_user_agent_profiles(self, user_id: int) -> List[Dict[str, Any]]:
        """获取用户创建的智能体列表（含关联信息）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT ap.id, ap.name, ap.description, ap.icon,
                               ap.is_active, ap.created_by, ap.status,
                               ap.created_at, ap.updated_at, ap.system_prompt
                        FROM agent_profiles ap
                        WHERE ap.created_by = %s
                        ORDER BY ap.created_at DESC
                    """, (user_id,))
                    profiles = [self._row_to_dict(row, cursor) for row in cursor.fetchall()]

                    for profile in profiles:
                        profile['mcp_servers'] = self._fetch_profile_mcp_servers(cursor, profile['id'])

                        cursor.execute("""
                            SELECT s.id, s.name, s.dir_path, s.description
                            FROM agent_profile_skills aps
                            JOIN skills s ON aps.skill_id = s.id
                            WHERE aps.agent_profile_id = %s
                        """, (profile['id'],))
                        profile['skills'] = [self._row_to_dict(r, cursor) for r in cursor.fetchall()]

                    return profiles
        except Exception as e:
            print(f"获取用户智能体列表失败: {e}")
            return []

    def create_user_agent_profile(self, user_id: int, name: str,
                                   description: str = '', icon: str = '🤖',
                                   mcp_server_ids: List[int] = None,
                                   system_prompt: str = None,
                                   skill_ids: List[int] = None,
                                   status: str = 'draft') -> Optional[Dict[str, Any]]:
        """用户创建智能体（支持关联MCP/skills）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO agent_profiles (name, description, icon, system_prompt, created_by, is_default, is_active, status)
                        VALUES (%s, %s, %s, %s, %s, FALSE, TRUE, %s)
                        RETURNING id
                    """, (name, description, icon, system_prompt, user_id, status))
                    row = cursor.fetchone()
                    profile_id = row[0]

                    if mcp_server_ids:
                        self._insert_mcp_relations(cursor, profile_id, mcp_server_ids)

                    if skill_ids:
                        for sid in skill_ids:
                            cursor.execute("""
                                INSERT INTO agent_profile_skills (agent_profile_id, skill_id)
                                VALUES (%s, %s) ON CONFLICT DO NOTHING
                            """, (profile_id, sid))

                    # 创建者自动获得该智能体权限
                    cursor.execute("""
                        INSERT INTO user_agent_profile_permissions (user_id, agent_profile_id)
                        VALUES (%s, %s) ON CONFLICT DO NOTHING
                    """, (user_id, profile_id))

                    conn.commit()
                    return self.get_profile_by_id(profile_id)
        except Exception as e:
            import traceback
            print(f"用户创建智能体失败: {e}")
            traceback.print_exc()
            return None

    def update_user_agent_profile(self, user_id: int, profile_id: int,
                                   **kwargs) -> Optional[Dict[str, Any]]:
        """用户更新自己创建的智能体"""
        allowed_fields = {'name', 'description', 'icon', 'system_prompt', 'status'}
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        mcp_server_ids = kwargs.get('mcp_servers') or kwargs.get('mcp_server_ids')
        skill_ids = kwargs.get('skill_ids')

        if not updates and mcp_server_ids is None and skill_ids is None:
            return self.get_profile_by_id(profile_id)
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 验证所有权
                    cursor.execute(
                        "SELECT id FROM agent_profiles WHERE id = %s AND created_by = %s",
                        (profile_id, user_id)
                    )
                    if not cursor.fetchone():
                        return None

                    if updates:
                        set_parts = []
                        params = []
                        for field, value in updates.items():
                            set_parts.append(f"{field} = %s")
                            params.append(value)
                        set_parts.append("updated_at = CURRENT_TIMESTAMP")
                        params.append(profile_id)
                        cursor.execute(f"""
                            UPDATE agent_profiles
                            SET {', '.join(set_parts)}
                            WHERE id = %s
                        """, params)

                    if mcp_server_ids is not None:
                        cursor.execute(
                            "DELETE FROM agent_profile_mcp_servers WHERE agent_profile_id = %s",
                            (profile_id,)
                        )
                        self._insert_mcp_relations(cursor, profile_id, mcp_server_ids)

                    if skill_ids is not None:
                        cursor.execute(
                            "DELETE FROM agent_profile_skills WHERE agent_profile_id = %s",
                            (profile_id,)
                        )
                        for sid in skill_ids:
                            cursor.execute("""
                                INSERT INTO agent_profile_skills (agent_profile_id, skill_id)
                                VALUES (%s, %s) ON CONFLICT DO NOTHING
                            """, (profile_id, sid))

                    conn.commit()
                    return self.get_profile_by_id(profile_id)
        except Exception as e:
            print(f"用户更新智能体失败: {e}")
            return None

    def delete_user_agent_profile(self, user_id: int, profile_id: int) -> bool:
        """用户删除自己创建的智能体"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 验证所有权
                    cursor.execute(
                        "SELECT id FROM agent_profiles WHERE id = %s AND created_by = %s",
                        (profile_id, user_id)
                    )
                    if not cursor.fetchone():
                        return False
                    cursor.execute(
                        "DELETE FROM agent_profile_mcp_servers WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    cursor.execute(
                        "DELETE FROM agent_profile_skills WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    cursor.execute(
                        "DELETE FROM user_agent_profile_permissions WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    cursor.execute(
                        "DELETE FROM agent_profile_group_permissions WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    cursor.execute(
                        "DELETE FROM agent_profiles WHERE id = %s AND created_by = %s",
                        (profile_id, user_id)
                    )
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            print(f"用户删除智能体失败: {e}")
            return False

    # ========== 智能体权限管理 ==========

    def get_agent_profile_permitted_user_ids(self, profile_id: int) -> List[int]:
        """获取该智能体已分配的用户 ID 列表"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT user_id FROM user_agent_profile_permissions WHERE agent_profile_id = %s ORDER BY user_id",
                        (profile_id,)
                    )
                    return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"获取智能体用户权限失败: {e}")
            return []

    def get_agent_profile_permitted_group_ids(self, profile_id: int) -> List[int]:
        """获取该智能体已分配的用户组 ID 列表"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT group_id FROM agent_profile_group_permissions WHERE agent_profile_id = %s ORDER BY group_id",
                        (profile_id,)
                    )
                    return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"获取智能体用户组权限失败: {e}")
            return []

    def set_agent_profile_permissions(self, profile_id: int, user_ids: List[int], group_ids: List[int]) -> bool:
        """全量替换该智能体的用户+用户组权限（自动保留创建者权限）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 查询创建者，确保创建者始终在权限列表中
                    cursor.execute(
                        "SELECT created_by FROM agent_profiles WHERE id = %s",
                        (profile_id,)
                    )
                    row = cursor.fetchone()
                    creator_id = row[0] if row else None

                    # 合并创建者到 user_ids（去重）
                    final_user_ids = list(set(user_ids))
                    if creator_id and creator_id not in final_user_ids:
                        final_user_ids.append(creator_id)

                    # 清除旧的用户权限
                    cursor.execute(
                        "DELETE FROM user_agent_profile_permissions WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    # 清除旧的用户组权限
                    cursor.execute(
                        "DELETE FROM agent_profile_group_permissions WHERE agent_profile_id = %s",
                        (profile_id,)
                    )
                    # 插入新的用户权限
                    for uid in final_user_ids:
                        cursor.execute(
                            "INSERT INTO user_agent_profile_permissions (user_id, agent_profile_id) VALUES (%s, %s)",
                            (uid, profile_id)
                        )
                    # 插入新的用户组权限
                    for gid in group_ids:
                        cursor.execute(
                            "INSERT INTO agent_profile_group_permissions (agent_profile_id, group_id) VALUES (%s, %s)",
                            (profile_id, gid)
                        )
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"设置智能体权限失败: {e}")
            return False

    # ========== 会话关联 ==========

    def get_conversation_profile_id(self, conversation_id: int) -> Optional[int]:
        """获取会话绑定的智能体配置 ID"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT agent_profile_id FROM sessions WHERE id = %s",
                        (conversation_id,)
                    )
                    row = cursor.fetchone()
                    if row:
                        return row[0]
                    return None
        except Exception as e:
            print(f"获取会话智能体配置失败: {e}")
            return None
