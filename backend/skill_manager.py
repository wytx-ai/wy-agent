"""
技能管理模块
负责 skills 表的数据库操作（CRUD）+ 自动写入 SKILL.md 文件
"""
import os
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging


# 技能文件统一存放在项目根目录的 skills/ 下
SKILLS_BASE_DIR = Path(__file__).resolve().parent.parent / "skills"


class SkillManager:
    """技能管理器"""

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
        """确保 skills 表存在，并补齐 content 列"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS skills (
                            id          SERIAL PRIMARY KEY,
                            name        VARCHAR(255) NOT NULL UNIQUE,
                            description TEXT,
                            content     TEXT,
                            dir_path    VARCHAR(1024) NOT NULL DEFAULT '',
                            is_active   BOOLEAN NOT NULL DEFAULT TRUE,
                            created_by  INTEGER,
                            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    # 兼容旧表：如果 content 列不存在则添加
                    cursor.execute("""
                        DO $$
                        BEGIN
                            IF NOT EXISTS (
                                SELECT 1 FROM information_schema.columns
                                WHERE table_name = 'skills' AND column_name = 'content'
                            ) THEN
                                ALTER TABLE skills ADD COLUMN content TEXT;
                            END IF;
                        END $$;
                    """)
                conn.commit()
                self.logger.info("skills 表已就绪")
        except Exception as e:
            self.logger.error(f"创建 skills 表失败: {e}")

    # ========== 文件写入 ==========

    @staticmethod
    def _write_skill_file(name: str, content: str) -> str:
        """将 markdown 内容写入 skills/{name}/SKILL.md，返回目录路径"""
        skill_dir = SKILLS_BASE_DIR / name
        skill_dir.mkdir(parents=True, exist_ok=True)
        skill_file = skill_dir / "SKILL.md"
        skill_file.write_text(content, encoding="utf-8")
        return str(skill_dir)

    @staticmethod
    def _read_skill_file(dir_path: str) -> Optional[str]:
        """从 dir_path/SKILL.md 读取内容"""
        try:
            skill_file = Path(dir_path) / "SKILL.md"
            if skill_file.exists():
                return skill_file.read_text(encoding="utf-8")
        except Exception:
            pass
        return None

    @staticmethod
    def _delete_skill_dir(name: str):
        """删除技能目录"""
        import shutil
        skill_dir = SKILLS_BASE_DIR / name
        if skill_dir.exists():
            shutil.rmtree(skill_dir, ignore_errors=True)

    # ========== 查询 ==========

    def _row_to_dict(self, row, cursor) -> Dict[str, Any]:
        """将数据库行转为字典"""
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))

    def _enrich_with_content(self, skill: Dict[str, Any]) -> Dict[str, Any]:
        """如果 DB 中没有 content，尝试从文件读取"""
        if not skill.get("content") and skill.get("dir_path"):
            skill["content"] = self._read_skill_file(skill["dir_path"]) or ""
        return skill

    def get_all_skills(self) -> List[Dict[str, Any]]:
        """获取所有技能"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, name, description, content, dir_path, is_active,
                               created_by, created_at, updated_at
                        FROM skills
                        ORDER BY created_at DESC
                    """)
                    rows = cursor.fetchall()
                    return [self._enrich_with_content(self._row_to_dict(row, cursor)) for row in rows]
        except Exception as e:
            self.logger.error(f"获取所有技能失败: {e}")
            return []

    def get_active_skills(self) -> List[Dict[str, Any]]:
        """获取所有启用的技能"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, name, description, content, dir_path, is_active,
                               created_by, created_at, updated_at
                        FROM skills
                        WHERE is_active = TRUE
                        ORDER BY created_at ASC
                    """)
                    rows = cursor.fetchall()
                    return [self._enrich_with_content(self._row_to_dict(row, cursor)) for row in rows]
        except Exception as e:
            self.logger.error(f"获取启用的技能失败: {e}")
            return []

    def get_skill_by_id(self, skill_id: int) -> Optional[Dict[str, Any]]:
        """根据 ID 获取技能"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, name, description, content, dir_path, is_active,
                               created_by, created_at, updated_at
                        FROM skills
                        WHERE id = %s
                    """, (skill_id,))
                    row = cursor.fetchone()
                    if row:
                        return self._enrich_with_content(self._row_to_dict(row, cursor))
                    return None
        except Exception as e:
            self.logger.error(f"获取技能失败: {e}")
            return None

    # ========== 创建 ==========

    def create_skill(self, name: str, content: str = '', description: str = '',
                     created_by: int = None) -> Optional[Dict[str, Any]]:
        """创建技能：写入文件 + 入库"""
        try:
            # 写 SKILL.md 文件
            dir_path = self._write_skill_file(name, content)

            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO skills (name, content, dir_path, description, created_by)
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING id, name, description, content, dir_path, is_active,
                                  created_by, created_at, updated_at
                    """, (name, content, dir_path, description, created_by))
                    row = cursor.fetchone()
                    conn.commit()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            import traceback
            print(f"创建技能失败: {e}")
            traceback.print_exc()
            return None

    # ========== 更新 ==========

    def update_skill(self, skill_id: int, **kwargs) -> Optional[Dict[str, Any]]:
        """更新技能，支持部分更新。如果 content 变化则同步写文件"""
        allowed_fields = {'name', 'content', 'description', 'is_active'}
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}

        if not updates:
            return self.get_skill_by_id(skill_id)

        # 如果改了 content 或 name，需要更新文件
        existing = self.get_skill_by_id(skill_id)
        if not existing:
            return None

        new_name = updates.get('name', existing['name'])
        new_content = updates.get('content', existing.get('content', ''))

        # 如果改了名字，删旧目录
        if 'name' in updates and updates['name'] != existing['name']:
            self._delete_skill_dir(existing['name'])

        # 写入文件
        if 'content' in updates or 'name' in updates:
            dir_path = self._write_skill_file(new_name, new_content)
            updates['dir_path'] = dir_path

        try:
            set_parts = []
            params = []
            for field, value in updates.items():
                set_parts.append(f"{field} = %s")
                params.append(value)
            set_parts.append("updated_at = CURRENT_TIMESTAMP")
            params.append(skill_id)

            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(f"""
                        UPDATE skills
                        SET {', '.join(set_parts)}
                        WHERE id = %s
                        RETURNING id, name, description, content, dir_path, is_active,
                                  created_by, created_at, updated_at
                    """, params)
                    row = cursor.fetchone()
                    conn.commit()
                    if row:
                        return self._row_to_dict(row, cursor)
                    return None
        except Exception as e:
            self.logger.error(f"更新技能失败: {e}")
            return None

    # ========== 删除 ==========

    def delete_skill(self, skill_id: int) -> bool:
        """删除技能：删数据库记录 + 删文件目录"""
        try:
            # 先查出名字用于删目录
            existing = self.get_skill_by_id(skill_id)

            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 先删除关联
                    cursor.execute(
                        "DELETE FROM agent_profile_skills WHERE skill_id = %s",
                        (skill_id,)
                    )
                    cursor.execute("DELETE FROM skills WHERE id = %s", (skill_id,))
                    conn.commit()
                    deleted = cursor.rowcount > 0

            # 删除文件目录
            if deleted and existing:
                self._delete_skill_dir(existing['name'])

            return deleted
        except Exception as e:
            self.logger.error(f"删除技能失败: {e}")
            return False

    # ========== 启用/停用 ==========

    def toggle_skill_active(self, skill_id: int, is_active: bool) -> bool:
        """切换技能启用/停用状态"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        UPDATE skills
                        SET is_active = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                    """, (is_active, skill_id))
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"切换技能状态失败: {e}")
            return False
