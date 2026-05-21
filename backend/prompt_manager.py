"""
提示词管理模块
负责所有提示词相关的数据库操作
"""
from typing import Optional, List, Dict, Any
import logging


class PromptManager:
    """提示词管理器"""
    
    def __init__(self, db_config: Dict[str, str]):
        """
        初始化提示词管理器
        
        Args:
            db_config: 数据库配置
        """
        self.db_config = db_config
        self.logger = logging.getLogger(__name__)
    
    def get_connection(self):
        """获取数据库连接"""
        from db_utils import connect
        try:
            connection = connect(self.db_config)
            return connection
        except Exception as e:
            self.logger.error(f"数据库连接失败: {e}")
            raise
    
    # ========== 系统提示词相关 ==========
    
    def get_default_system_prompt(self) -> Optional[Dict[str, Any]]:
        """
        获取默认系统提示词
        
        Returns:
            默认系统提示词信息，如果不存在则返回 None
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, name, content, description, is_active, sort_order, 
                               created_by, created_at, updated_at
                        FROM prompts
                        WHERE type = 'system' AND is_default = TRUE
                        LIMIT 1
                    """)
                    row = cursor.fetchone()
                    if row:
                        return {
                            'id': row[0],
                            'name': row[1],
                            'content': row[2],
                            'description': row[3],
                            'is_active': row[4],
                            'sort_order': row[5],
                            'created_by': row[6],
                            'created_at': row[7],
                            'updated_at': row[8]
                        }
                    return None
        except Exception as e:
            self.logger.error(f"获取默认系统提示词失败: {e}")
            return None
    
    def get_system_prompts(self, is_active_only: bool = False) -> List[Dict[str, Any]]:
        """
        获取所有系统提示词
        
        Args:
            is_active_only: 是否只返回启用的提示词
            
        Returns:
            系统提示词列表
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    if is_active_only:
                        query = """
                            SELECT id, name, content, description, is_default, is_active, 
                                   sort_order, created_by, created_at, updated_at
                            FROM prompts
                            WHERE type = 'system' AND is_active = TRUE
                            ORDER BY sort_order ASC, created_at DESC
                        """
                    else:
                        query = """
                            SELECT id, name, content, description, is_default, is_active, 
                                   sort_order, created_by, created_at, updated_at
                            FROM prompts
                            WHERE type = 'system'
                            ORDER BY sort_order ASC, created_at DESC
                        """
                    
                    cursor.execute(query)
                    rows = cursor.fetchall()
                    return [{
                        'id': row[0],
                        'name': row[1],
                        'content': row[2],
                        'description': row[3],
                        'is_default': row[4],
                        'is_active': row[5],
                        'sort_order': row[6],
                        'created_by': row[7],
                        'created_at': row[8],
                        'updated_at': row[9]
                    } for row in rows]
        except Exception as e:
            self.logger.error(f"获取系统提示词列表失败: {e}")
            return []
    
    def create_system_prompt(
        self,
        name: str,
        content: str,
        created_by: int,
        description: Optional[str] = None,
        is_active: bool = False,
        sort_order: int = 0
    ) -> Optional[Dict[str, Any]]:
        """
        创建系统提示词（管理员操作）- 默认为禁用状态
        
        Args:
            name: 提示词名称
            content: 提示词内容
            created_by: 创建者ID（管理员）
            description: 提示词描述
            is_active: 是否启用（默认为 False）
            sort_order: 排序顺序
            
        Returns:
            创建的提示词信息
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 创建新提示词（is_default 默认为 FALSE）
                    cursor.execute("""
                        INSERT INTO prompts (name, content, description, type, is_default, 
                                           is_active, sort_order, created_by)
                        VALUES (%s, %s, %s, 'system', FALSE, %s, %s, %s)
                        RETURNING id, name, content, description, is_default, is_active, 
                                  sort_order, created_by, created_at, updated_at
                    """, (name, content, description, is_active, sort_order, created_by))
                    
                    row = cursor.fetchone()
                    conn.commit()
                    
                    if row:
                        return {
                            'id': row[0],
                            'name': row[1],
                            'content': row[2],
                            'description': row[3],
                            'is_default': row[4],
                            'is_active': row[5],
                            'sort_order': row[6],
                            'created_by': row[7],
                            'created_at': row[8],
                            'updated_at': row[9]
                        }
                    return None
        except Exception as e:
            self.logger.error(f"创建系统提示词失败: {e}")
            return None
    
    def update_system_prompt(
        self,
        prompt_id: int,
        updated_by: int,
        name: Optional[str] = None,
        content: Optional[str] = None,
        description: Optional[str] = None,
        is_active: Optional[bool] = None,
        sort_order: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        更新系统提示词（不包含设置默认，默认提示词需通过单独的 set_default_system_prompt 方法设置）
        
        Args:
            prompt_id: 提示词ID
            updated_by: 更新者ID（管理员）
            name: 新名称
            content: 新内容
            description: 新描述
            is_active: 是否启用
            sort_order: 新排序顺序
            
        Returns:
            更新后的提示词信息，如果不存在则返回 None
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 检查提示词是否存在且为系统提示词
                    cursor.execute("""
                        SELECT id FROM prompts 
                        WHERE id = %s AND type = 'system'
                    """, (prompt_id,))
                    
                    if not cursor.fetchone():
                        return None
                    
                    # 构建更新SQL
                    update_fields = []
                    values = []
                    
                    if name is not None:
                        update_fields.append("name = %s")
                        values.append(name)
                    
                    if content is not None:
                        update_fields.append("content = %s")
                        values.append(content)
                    
                    if description is not None:
                        update_fields.append("description = %s")
                        values.append(description)
                    
                    if is_active is not None:
                        update_fields.append("is_active = %s")
                        values.append(is_active)
                    
                    if sort_order is not None:
                        update_fields.append("sort_order = %s")
                        values.append(sort_order)
                    
                    # 总是更新 updated_at
                    update_fields.append("updated_at = CURRENT_TIMESTAMP")
                    
                    if not update_fields:
                        # 没有需要更新的字段，直接返回当前数据
                        cursor.execute("""
                            SELECT id, name, content, description, is_default, is_active, 
                                   sort_order, created_by, created_at, updated_at
                            FROM prompts
                            WHERE id = %s AND type = 'system'
                        """, (prompt_id,))
                        row = cursor.fetchone()
                        if row:
                            return {
                                'id': row[0],
                                'name': row[1],
                                'content': row[2],
                                'description': row[3],
                                'is_default': row[4],
                                'is_active': row[5],
                                'sort_order': row[6],
                                'created_by': row[7],
                                'created_at': row[8],
                                'updated_at': row[9]
                            }
                        return None
                    
                    # 添加 WHERE 条件的参数
                    values.append(prompt_id)
                    
                    query = f"""
                        UPDATE prompts 
                        SET {', '.join(update_fields)}
                        WHERE id = %s AND type = 'system'
                        RETURNING id, name, content, description, is_default, is_active, 
                                  sort_order, created_by, created_at, updated_at
                    """
                    
                    cursor.execute(query, values)
                    row = cursor.fetchone()
                    conn.commit()
                    
                    if row:
                        return {
                            'id': row[0],
                            'name': row[1],
                            'content': row[2],
                            'description': row[3],
                            'is_default': row[4],
                            'is_active': row[5],
                            'sort_order': row[6],
                            'created_by': row[7],
                            'created_at': row[8],
                            'updated_at': row[9]
                        }
                    return None
        except Exception as e:
            self.logger.error(f"更新系统提示词失败: {e}")
            return None
    
    def delete_system_prompt(self, prompt_id: int) -> bool:
        """
        删除系统提示词
        
        Args:
            prompt_id: 提示词ID
            
        Returns:
            是否删除成功
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        DELETE FROM prompts 
                        WHERE id = %s AND type = 'system'
                    """, (prompt_id,))
                    conn.commit()
                    return cursor.rowcount == 1
        except Exception as e:
            self.logger.error(f"删除系统提示词失败: {e}")
            return False
    
    def set_default_system_prompt(self, prompt_id: int) -> bool:
        """
        设置默认系统提示词（只有启用的提示词才能设为默认）
        
        Args:
            prompt_id: 提示词ID
            
        Returns:
            是否设置成功
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 检查提示词是否存在、是系统提示词且已启用
                    cursor.execute("""
                        SELECT id, is_active FROM prompts 
                        WHERE id = %s AND type = 'system'
                    """, (prompt_id,))
                    
                    result = cursor.fetchone()
                    if not result:
                        return False
                    
                    # 如果提示词未启用，不能设为默认
                    if not result[1]:  # is_active
                        self.logger.warning(f"提示词 {prompt_id} 未启用，不能设为默认")
                        return False
                    
                    # 取消所有默认标记
                    cursor.execute("""
                        UPDATE prompts 
                        SET is_default = FALSE 
                        WHERE type = 'system' AND is_default = TRUE
                    """)
                    
                    # 设置新的默认提示词
                    cursor.execute("""
                        UPDATE prompts 
                        SET is_default = TRUE, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s AND type = 'system'
                    """, (prompt_id,))
                    
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"设置默认系统提示词失败: {e}")
            return False
    
    def toggle_system_prompt_active(self, prompt_id: int, is_active: bool) -> bool:
        """
        切换系统提示词的启用状态
        
        Args:
            prompt_id: 提示词ID
            is_active: 是否启用
            
        Returns:
            是否操作成功
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        UPDATE prompts 
                        SET is_active = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s AND type = 'system'
                    """, (is_active, prompt_id))
                    conn.commit()
                    return cursor.rowcount == 1
        except Exception as e:
            self.logger.error(f"切换系统提示词状态失败: {e}")
            return False
    
    def batch_update_system_prompts_order(self, prompt_orders: List[Dict[str, int]]) -> bool:
        """
        批量更新系统提示词的排序顺序
        
        Args:
            prompt_orders: 提示词ID和排序的列表，如 [{'id': 1, 'sort_order': 0}, {'id': 2, 'sort_order': 1}]
            
        Returns:
            是否更新成功
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    for item in prompt_orders:
                        cursor.execute("""
                            UPDATE prompts 
                            SET sort_order = %s, updated_at = CURRENT_TIMESTAMP
                            WHERE id = %s AND type = 'system'
                        """, (item['sort_order'], item['id']))
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"批量更新系统提示词排序失败: {e}")
            return False
    
    # ========== 用户提示词相关 ==========
    
    def get_user_prompts(self, user_id: int) -> List[Dict[str, Any]]:
        """
        获取用户的所有个人提示词
        
        Args:
            user_id: 用户ID
            
        Returns:
            用户提示词列表
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, name, content, description, created_at, updated_at
                        FROM prompts
                        WHERE type = 'user' AND user_id = %s
                        ORDER BY created_at DESC
                    """, (user_id,))
                    
                    rows = cursor.fetchall()
                    return [{
                        'id': row[0],
                        'name': row[1],
                        'content': row[2],
                        'description': row[3],
                        'created_at': row[4],
                        'updated_at': row[5]
                    } for row in rows]
        except Exception as e:
            self.logger.error(f"获取用户提示词列表失败: {e}")
            return []
    
    def get_all_user_prompts(self) -> List[Dict[str, Any]]:
        """
        获取所有用户的个人提示词（管理员功能）
        
        Returns:
            所有用户提示词列表，包含用户信息
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT 
                            p.id, 
                            p.name, 
                            p.content, 
                            p.description, 
                            p.user_id,
                            p.created_at, 
                            p.updated_at,
                            u.username,
                            u.full_name
                        FROM prompts p
                        LEFT JOIN users u ON p.user_id = u.id
                        WHERE p.type = 'user'
                        ORDER BY p.created_at DESC
                    """)
                    
                    rows = cursor.fetchall()
                    return [{
                        'id': row[0],
                        'name': row[1],
                        'content': row[2],
                        'description': row[3],
                        'user_id': row[4],
                        'created_at': row[5],
                        'updated_at': row[6],
                        'username': row[7],
                        'full_name': row[8] or row[7]  # 如果没有全名，使用用户名
                    } for row in rows]
        except Exception as e:
            self.logger.error(f"获取所有用户提示词列表失败: {e}")
            return []
    
    def convert_user_prompt_to_system(
        self,
        user_prompt_id: int,
        admin_user_id: int,
        name: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        将用户提示词复制为系统提示词（保留原用户提示词）
        
        Args:
            user_prompt_id: 用户提示词ID
            admin_user_id: 执行转换的管理员ID
            name: 新系统提示词名称（如果为None，则使用原名称）
            
        Returns:
            新创建的系统提示词信息，如果失败则返回 None
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 1. 获取用户提示词信息
                    cursor.execute("""
                        SELECT name, content, description
                        FROM prompts
                        WHERE id = %s AND type = 'user'
                    """, (user_prompt_id,))
                    
                    user_prompt = cursor.fetchone()
                    if not user_prompt:
                        return None
                    
                    original_name = user_prompt[0]
                    content = user_prompt[1]
                    description = user_prompt[2]
                    
                    # 2. 确定新系统提示词的名称
                    new_name = name if name else f"{original_name}（来自用户）"
                    
                    # 3. 获取当前系统提示词的最大排序值
                    cursor.execute("""
                        SELECT COALESCE(MAX(sort_order), 0) + 1
                        FROM prompts
                        WHERE type = 'system'
                    """)
                    max_sort_order = cursor.fetchone()[0]
                    
                    # 4. 创建新的系统提示词（默认为禁用状态）
                    cursor.execute("""
                        INSERT INTO prompts (name, content, description, type, is_default, 
                                           is_active, sort_order, created_by)
                        VALUES (%s, %s, %s, 'system', FALSE, FALSE, %s, %s)
                        RETURNING id, name, content, description, is_default, is_active, 
                                  sort_order, created_by, created_at, updated_at
                    """, (new_name, content, description, max_sort_order, admin_user_id))
                    
                    row = cursor.fetchone()
                    conn.commit()
                    
                    if row:
                        return {
                            'id': row[0],
                            'name': row[1],
                            'content': row[2],
                            'description': row[3],
                            'is_default': row[4],
                            'is_active': row[5],
                            'sort_order': row[6],
                            'created_by': row[7],
                            'created_at': row[8],
                            'updated_at': row[9]
                        }
                    return None
        except Exception as e:
            self.logger.error(f"将用户提示词转换为系统提示词失败: {e}")
            return None
    
    def create_user_prompt(
        self,
        user_id: int,
        name: str,
        content: str,
        description: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        创建用户个人提示词
        
        Args:
            user_id: 用户ID
            name: 提示词名称
            content: 提示词内容
            description: 提示词描述
            
        Returns:
            创建的提示词信息
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO prompts (name, content, description, type, user_id)
                        VALUES (%s, %s, %s, 'user', %s)
                        RETURNING id, name, content, description, created_at, updated_at
                    """, (name, content, description, user_id))
                    
                    row = cursor.fetchone()
                    conn.commit()
                    
                    if row:
                        return {
                            'id': row[0],
                            'name': row[1],
                            'content': row[2],
                            'description': row[3],
                            'created_at': row[4],
                            'updated_at': row[5]
                        }
                    return None
        except Exception as e:
            self.logger.error(f"创建用户提示词失败: {e}")
            return None
    
    def update_user_prompt(
        self,
        prompt_id: int,
        user_id: int,
        name: Optional[str] = None,
        content: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        更新用户个人提示词
        
        Args:
            prompt_id: 提示词ID
            user_id: 用户ID
            name: 新名称
            content: 新内容
            description: 新描述
            
        Returns:
            更新后的提示词信息，如果不存在或无权限则返回 None
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 构建更新SQL
                    update_fields = []
                    values = []
                    
                    if name is not None:
                        update_fields.append("name = %s")
                        values.append(name)
                    
                    if content is not None:
                        update_fields.append("content = %s")
                        values.append(content)
                    
                    if description is not None:
                        update_fields.append("description = %s")
                        values.append(description)
                    
                    # 总是更新 updated_at
                    update_fields.append("updated_at = CURRENT_TIMESTAMP")
                    
                    if not update_fields:
                        # 没有需要更新的字段，直接返回当前数据
                        cursor.execute("""
                            SELECT id, name, content, description, created_at, updated_at
                            FROM prompts
                            WHERE id = %s AND type = 'user' AND user_id = %s
                        """, (prompt_id, user_id))
                        row = cursor.fetchone()
                        if row:
                            return {
                                'id': row[0],
                                'name': row[1],
                                'content': row[2],
                                'description': row[3],
                                'created_at': row[4],
                                'updated_at': row[5]
                            }
                        return None
                    
                    # 添加 WHERE 条件的参数
                    values.extend([prompt_id, user_id])
                    
                    query = f"""
                        UPDATE prompts 
                        SET {', '.join(update_fields)}
                        WHERE id = %s AND type = 'user' AND user_id = %s
                        RETURNING id, name, content, description, created_at, updated_at
                    """
                    
                    cursor.execute(query, values)
                    row = cursor.fetchone()
                    conn.commit()
                    
                    if row:
                        return {
                            'id': row[0],
                            'name': row[1],
                            'content': row[2],
                            'description': row[3],
                            'created_at': row[4],
                            'updated_at': row[5]
                        }
                    return None
        except Exception as e:
            self.logger.error(f"更新用户提示词失败: {e}")
            return None
    
    def delete_user_prompt(self, prompt_id: int, user_id: int) -> bool:
        """
        删除用户个人提示词
        
        Args:
            prompt_id: 提示词ID
            user_id: 用户ID
            
        Returns:
            是否删除成功
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 先检查用户是否正在使用这个提示词
                    cursor.execute("""
                        SELECT current_prompt_id FROM users WHERE id = %s
                    """, (user_id,))
                    
                    user = cursor.fetchone()
                    if user and user[0] == prompt_id:
                        # 如果正在使用，先清除
                        cursor.execute("""
                            UPDATE users SET current_prompt_id = NULL WHERE id = %s
                        """, (user_id,))
                    
                    # 删除提示词
                    cursor.execute("""
                        DELETE FROM prompts 
                        WHERE id = %s AND type = 'user' AND user_id = %s
                    """, (prompt_id, user_id))
                    
                    conn.commit()
                    return cursor.rowcount == 1
        except Exception as e:
            self.logger.error(f"删除用户提示词失败: {e}")
            return False
    
    # ========== 用户当前提示词相关 ==========
    
    def set_user_current_prompt(self, user_id: int, prompt_id: Optional[int]) -> bool:
        """
        设置用户当前使用的提示词
        
        Args:
            user_id: 用户ID
            prompt_id: 提示词ID（可以是系统提示词或个人提示词，None表示使用默认）
            
        Returns:
            是否设置成功
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 先查出用户角色，用于区分管理员与普通用户
                    cursor.execute("""
                        SELECT role 
                        FROM users 
                        WHERE id = %s
                    """, (user_id,))
                    user_row = cursor.fetchone()
                    if not user_row:
                        return False
                    user_role = user_row[0]
                    is_admin = (user_role == 'admin')

                    if prompt_id is not None:
                        # 检查提示词是否存在，且用户有权限使用
                        cursor.execute("""
                            SELECT id, type, user_id, is_active 
                            FROM prompts 
                            WHERE id = %s
                        """, (prompt_id,))
                        
                        prompt = cursor.fetchone()
                        if not prompt:
                            return False
                        
                        prompt_type = prompt[1]
                        prompt_user_id = prompt[2]
                        prompt_is_active = prompt[3]
                        
                        # 如果是系统提示词，普通用户只能使用启用的；管理员可以使用禁用的
                        if prompt_type == 'system' and not prompt_is_active and not is_admin:
                            return False
                        
                        # 如果是用户提示词，检查是否属于该用户（管理员可以选择任何用户的提示词）
                        if prompt_type == 'user' and prompt_user_id != user_id and not is_admin:
                            return False
                    
                    # 更新用户当前提示词
                    cursor.execute("""
                        UPDATE users 
                        SET current_prompt_id = %s 
                        WHERE id = %s
                    """, (prompt_id, user_id))
                    
                    conn.commit()
                    return cursor.rowcount == 1
        except Exception as e:
            self.logger.error(f"设置用户当前提示词失败: {e}")
            return False
    
    def get_user_current_prompt(self, user_id: int) -> Optional[Dict[str, Any]]:
        """
        获取用户当前使用的提示词
        
        Args:
            user_id: 用户ID
            
        Returns:
            当前提示词信息（包括ID和内容），如果未设置则返回默认提示词
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 先获取用户的 current_prompt_id
                    cursor.execute("""
                        SELECT current_prompt_id FROM users WHERE id = %s
                    """, (user_id,))
                    
                    user = cursor.fetchone()
                    if not user:
                        return None
                    
                    current_prompt_id = user[0]
                    
                    # 如果用户设置了当前提示词
                    if current_prompt_id:
                        cursor.execute("""
                            SELECT id, name, content, type 
                            FROM prompts 
                            WHERE id = %s
                        """, (current_prompt_id,))
                        
                        prompt = cursor.fetchone()
                        if prompt:
                            return {
                                'id': prompt[0],
                                'name': prompt[1],
                                'content': prompt[2],
                                'type': prompt[3]
                            }
                    
                    # 如果没有设置或找不到，返回默认系统提示词
                    cursor.execute("""
                        SELECT id, name, content, type 
                        FROM prompts 
                        WHERE type = 'system' AND is_default = TRUE
                        LIMIT 1
                    """)
                    
                    default_prompt = cursor.fetchone()
                    if default_prompt:
                        return {
                            'id': default_prompt[0],
                            'name': default_prompt[1],
                            'content': default_prompt[2],
                            'type': default_prompt[3]
                        }
                    
                    return None
        except Exception as e:
            self.logger.error(f"获取用户当前提示词失败: {e}")
            return None
    
    def get_user_current_prompt_content(self, user_id: int) -> Optional[str]:
        """
        获取用户当前使用的提示词内容（用于 AI 调用）
        
        Args:
            user_id: 用户ID
            
        Returns:
            提示词内容字符串
        """
        prompt = self.get_user_current_prompt(user_id)
        return prompt['content'] if prompt else None
