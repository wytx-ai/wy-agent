"""
Agent Server 配置管理模块
负责 agent_server_config 表的数据库操作（CRUD）
配置以 key-value 形式存储，支持分组和类型标注
"""
from typing import Optional, List, Dict, Any
import logging
import os


# 默认种子数据：首次启动时写入
_DEFAULT_CONFIGS = [
    {
        "key": "llm_model_name",
        "value": os.getenv("LLM_MODEL_NAME", "local-model"),
        "value_type": "string",
        "category": "llm",
        "label": "LLM 模型名称",
        "description": "Agent Server 使用的 LLM 模型标识",
    },
    {
        "key": "llm_api_base",
        "value": os.getenv("LLM_API_BASE", "http://127.0.0.1:8000/v1"),
        "value_type": "string",
        "category": "llm",
        "label": "LLM API 地址",
        "description": "OpenAI 兼容接口的 Base URL",
    },
    {
        "key": "llm_api_key",
        "value": os.getenv("LLM_API_KEY", ""),
        "value_type": "string",
        "category": "llm",
        "label": "LLM API 密钥",
        "description": "访问 LLM API 所需的密钥",
    },
    {
        "key": "llm_stream",
        "value": "true",
        "value_type": "bool",
        "category": "llm",
        "label": "启用流式输出",
        "description": "是否启用 LLM 流式返回",
    },
    {
        "key": "memory_max_tool_tokens",
        "value": "40000",
        "value_type": "int",
        "category": "memory",
        "label": "工具消息最大 Token",
        "description": "单条工具返回结果超过此 token 数时自动截断，原文落盘保存",
    },
    {
        "key": "memory_keep_recent_rounds",
        "value": "10",
        "value_type": "int",
        "category": "memory",
        "label": "保留最近轮数",
        "description": "滑动窗口大小：只向 LLM 提交最近 N 轮对话，更早的消息会被滚动摘要压缩（若启用）或直接丢弃",
    },
    {
        "key": "memory_store_dir",
        "value": "./memory_store",
        "value_type": "string",
        "category": "memory",
        "label": "落盘存储目录",
        "description": "超长工具结果落盘的目录路径",
    },
    {
        "key": "plan_enabled",
        "value": "true",
        "value_type": "bool",
        "category": "plan",
        "label": "启用计划模块",
        "description": "Agent 是否可自主创建和管理任务计划",
    },
    {
        "key": "plan_max_subtasks",
        "value": "20",
        "value_type": "int",
        "category": "plan",
        "label": "最大子任务数",
        "description": "单个计划允许的最大子任务数",
    },
    {
        "key": "compression_trigger_threshold",
        "value": "100000",
        "value_type": "int",
        "category": "compression",
        "label": "压缩触发阈值",
        "description": "当历史消息总 token 超过此值时，触发 LLM 对早期消息做摘要压缩",
    },
    {
        "key": "compression_keep_recent",
        "value": "3",
        "value_type": "int",
        "category": "compression",
        "label": "压缩保留轮数",
        "description": "压缩时保留最近 N 轮对话原文不压缩，确保最新上下文完整",
    },
    {
        "key": "react_max_iters",
        "value": "10",
        "value_type": "int",
        "category": "react",
        "label": "最大推理轮数",
        "description": "单次回复中大模型最多执行的 思考→工具调用 循环次数，防止死循环",
    },
    {
        "key": "platform_name",
        "value": os.getenv("PLATFORM_NAME", "WY-Agent"),
        "value_type": "string",
        "category": "platform",
        "label": "平台名称",
        "description": "显示在对话页、智能体广场、登录页等位置的平台名称",
    },
]


class AgentConfigManager:
    """Agent Server 配置管理器"""

    def __init__(self, db_config: Dict[str, str]):
        self.db_config = db_config
        self.logger = logging.getLogger(__name__)
        self.ensure_table()

    def get_connection(self):
        from db_utils import connect
        try:
            return connect(self.db_config)
        except Exception as e:
            self.logger.error(f"数据库连接失败: {e}")
            raise

    def ensure_table(self):
        """确保 agent_server_config 表存在，并填充默认种子数据"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS agent_server_config (
                            `key`       VARCHAR(100) PRIMARY KEY,
                            value       TEXT NOT NULL,
                            value_type  VARCHAR(20) NOT NULL DEFAULT 'string',
                            category    VARCHAR(50) NOT NULL DEFAULT 'general',
                            label       VARCHAR(255) NOT NULL DEFAULT '',
                            description TEXT,
                            updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                    """)
                conn.commit()
            self._seed_defaults()
            self.logger.info("agent_server_config 表已就绪")
        except Exception as e:
            self.logger.error(f"创建 agent_server_config 表失败: {e}")

    def _seed_defaults(self):
        """首次启动时用默认值填充，同时同步 label 和 description 的更新"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    for item in _DEFAULT_CONFIGS:
                        cursor.execute("""
                            INSERT INTO agent_server_config
                                (`key`, value, value_type, category, label, description)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            ON DUPLICATE KEY UPDATE
                                label = VALUES(label),
                                description = VALUES(description),
                                value_type = VALUES(value_type),
                                category = VALUES(category)
                        """, (
                            item["key"], item["value"], item["value_type"],
                            item["category"], item["label"], item["description"],
                        ))
                conn.commit()
        except Exception as e:
            self.logger.error(f"填充默认配置失败: {e}")

    # ========== 查询 ==========

    def _row_to_dict(self, row, cursor) -> Dict[str, Any]:
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))

    def get_all_config(self) -> List[Dict[str, Any]]:
        """获取所有配置行（供 UI 展示）"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT `key`, value, value_type, category, label, description, updated_at
                        FROM agent_server_config
                        ORDER BY category, `key`
                    """)
                    return [self._row_to_dict(row, cursor) for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"获取所有配置失败: {e}")
            return []

    def get_config_dict(self) -> Dict[str, Any]:
        """返回 {key: typed_value} 字典（供 payload 组装）"""
        rows = self.get_all_config()
        result = {}
        for row in rows:
            result[row["key"]] = self._cast_value(row["value"], row["value_type"])
        return result

    @staticmethod
    def _cast_value(value: str, value_type: str) -> Any:
        """将字符串值转为对应 Python 类型"""
        if value_type == "int":
            try:
                return int(value)
            except (ValueError, TypeError):
                return 0
        elif value_type == "bool":
            return value.lower() in ("true", "1", "yes")
        return value

    # ========== 更新 ==========

    def update_config(self, key: str, value: str) -> bool:
        """更新单个配置"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        UPDATE agent_server_config
                        SET value = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE `key` = %s
                    """, (value, key))
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"更新配置失败: {e}")
            return False

    def update_configs_batch(self, updates: Dict[str, str]) -> bool:
        """批量更新配置 {key: new_value_string}"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    for key, value in updates.items():
                        cursor.execute("""
                            UPDATE agent_server_config
                            SET value = %s, updated_at = CURRENT_TIMESTAMP
                            WHERE `key` = %s
                        """, (str(value), key))
                    conn.commit()
                    return True
        except Exception as e:
            self.logger.error(f"批量更新配置失败: {e}")
            return False
