"""Typed settings loaded from the project root .env file."""

import os
from pathlib import Path
from typing import Any, Dict

from env_loader import load_project_env


load_project_env(__file__)


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    return int(value) if value else default


def _env_optional(name: str) -> str | None:
    return os.getenv(name) or None


class BackendSettings:
    DB_CONFIG: Dict[str, Any] = {
        "host": os.getenv("BACKEND_DB_HOST", "localhost"),
        "port": _env_int("BACKEND_DB_PORT", 3306),
        "database": os.getenv("BACKEND_DB_NAME", "wy_agent"),
        "user": os.getenv("BACKEND_DB_USER", "root"),
        "password": os.getenv("BACKEND_DB_PASSWORD", ""),
    }
    AUTO_MIGRATE = _env_bool("AUTO_MIGRATE", True)

    AGENT_SERVICE_URL = os.getenv("AGENT_SERVICE_URL", "http://127.0.0.1:8004")
    AGENT_SERVICE_CHAT_ENDPOINT = f"{AGENT_SERVICE_URL}/agent/chat"

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me-for-local-development")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_DAYS = _env_int("JWT_EXPIRE_DAYS", 1)

    SERVER_HOST = os.getenv("BACKEND_SERVER_HOST", "0.0.0.0")
    SERVER_PORT = _env_int("BACKEND_SERVER_PORT", 8001)


class AgentSettings:
    SERVER_HOST = os.getenv("AGENT_SERVER_HOST", "0.0.0.0")
    SERVER_PORT = _env_int("AGENT_SERVER_PORT", 8004)

    LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME", "local-model")
    LLM_API_BASE = os.getenv("LLM_API_BASE", "http://127.0.0.1:8000/v1")
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_STREAM = _env_bool("LLM_STREAM", True)

    MEMORY_MAX_TOOL_TOKENS = _env_int("MEMORY_MAX_TOOL_TOKENS", 40000)
    MEMORY_KEEP_RECENT_ROUNDS = _env_int("MEMORY_KEEP_RECENT_ROUNDS", 10)
    MEMORY_STORE_DIR = os.getenv("MEMORY_STORE_DIR", "./memory_store")

    PLAN_ENABLED = _env_bool("PLAN_ENABLED", True)
    PLAN_MAX_SUBTASKS = _env_int("PLAN_MAX_SUBTASKS", 20)

    REACT_MAX_ITERS = _env_int("REACT_MAX_ITERS", 10)

    COMPRESSION_TRIGGER_THRESHOLD = _env_int("COMPRESSION_TRIGGER_THRESHOLD", 100000)
    COMPRESSION_KEEP_RECENT = _env_int("COMPRESSION_KEEP_RECENT", 3)

    ROLLING_SUMMARY_ENABLED = _env_bool("ROLLING_SUMMARY_ENABLED", True)
    ROLLING_SUMMARY_MAX_TOKENS = _env_int("ROLLING_SUMMARY_MAX_TOKENS", 2000)
    ROLLING_SUMMARY_MODEL_NAME = _env_optional("ROLLING_SUMMARY_MODEL_NAME")
    ROLLING_SUMMARY_API_BASE = _env_optional("ROLLING_SUMMARY_API_BASE")
    ROLLING_SUMMARY_API_KEY = _env_optional("ROLLING_SUMMARY_API_KEY")

    TOKENIZER_PATH = os.getenv("TOKENIZER_PATH", "./tokenizer")

    MYSQL_CONFIG = {
        "host": os.getenv("AGENT_MYSQL_HOST", os.getenv("BACKEND_DB_HOST", "localhost")),
        "port": _env_int("AGENT_MYSQL_PORT", _env_int("BACKEND_DB_PORT", 3306)),
        "db": os.getenv("AGENT_MYSQL_DB", os.getenv("BACKEND_DB_NAME", "wy_agent")),
        "user": os.getenv("AGENT_MYSQL_USER", os.getenv("BACKEND_DB_USER", "root")),
        "password": os.getenv("AGENT_MYSQL_PASSWORD", os.getenv("BACKEND_DB_PASSWORD", "")),
        "charset": "utf8mb4",
        "autocommit": False,
    }


class McpSettings:
    MCP_SERVER_NAME = os.getenv("MCP_SERVER_NAME", "wy-agent-mcp")
    MCP_SERVER_HOST = os.getenv("MCP_SERVER_HOST", "0.0.0.0")
    MCP_SERVER_PORT = _env_int("MCP_SERVER_PORT", 8002)
    MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8002/mcp/")
    MCP_WORKSPACE_DIR = Path(os.getenv("MCP_WORKSPACE_DIR", "./workspace")).resolve()

    @classmethod
    def get_mcp_server_config(cls) -> Dict[str, Any]:
        return {
            "name": cls.MCP_SERVER_NAME,
            "host": cls.MCP_SERVER_HOST,
            "port": cls.MCP_SERVER_PORT,
            "url": cls.MCP_SERVER_URL,
            "workspace_dir": str(cls.MCP_WORKSPACE_DIR),
        }
