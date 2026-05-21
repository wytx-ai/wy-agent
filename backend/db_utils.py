import re
from typing import Any, Dict, Optional

import pymysql
from pymysql.cursors import DictCursor as MySQLDictCursor


class RealDictCursor:
    """Compatibility marker for dict-style cursor results."""


class MySQLConnection:
    def __init__(self, conn):
        self._conn = conn

    def __enter__(self):
        self._conn.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        return self._conn.__exit__(exc_type, exc, tb)

    def cursor(self, cursor_factory: Optional[type] = None):
        cursor_cls = MySQLDictCursor if cursor_factory is RealDictCursor else None
        return MySQLCursor(self._conn.cursor(cursor_cls))

    def commit(self):
        return self._conn.commit()

    def rollback(self):
        return self._conn.rollback()

    def close(self):
        return self._conn.close()


class MySQLCursor:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        self._cursor.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        return self._cursor.__exit__(exc_type, exc, tb)

    def __iter__(self):
        return iter(self._cursor)

    def __getattr__(self, name):
        return getattr(self._cursor, name)

    @property
    def description(self):
        return self._cursor.description

    @property
    def rowcount(self):
        return self._cursor.rowcount

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    def execute(self, sql: str, params: Any = None):
        add_column_result = _execute_add_column_if_missing(self._cursor, sql)
        if add_column_result is not None:
            return add_column_result

        sql = _translate_sql(sql)
        if _is_unsupported_pg_do_block(sql):
            return 0

        row_id = _extract_where_id_param(sql, params)
        sql, returning = _strip_returning(sql)
        sql = _translate_on_conflict(sql)

        result = self._cursor.execute(sql, params)
        if returning:
            table = _extract_returning_table(sql)
            if table:
                row_id = self._cursor.lastrowid or row_id or _last_param(params)
                if row_id is not None:
                    return self._cursor.execute(
                        f"SELECT {returning} FROM {table} WHERE id = %s",
                        (row_id,),
                    )
        return result


def connect(db_config: Dict[str, Any]) -> MySQLConnection:
    cfg = dict(db_config)
    cfg.pop("options", None)
    cfg.setdefault("charset", "utf8mb4")
    cfg.setdefault("autocommit", False)
    return MySQLConnection(pymysql.connect(**cfg))


def create_database_if_missing(db_config: Dict[str, Any]) -> None:
    cfg = dict(db_config)
    database = cfg.pop("database")
    cfg.pop("options", None)
    cfg.setdefault("charset", "utf8mb4")
    conn = pymysql.connect(**cfg)
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()


def _translate_sql(sql: str) -> str:
    translated = sql
    translated = translated.replace("ILIKE", "LIKE")
    translated = re.sub(r"(\w+)\.created_at::date", r"DATE(\1.created_at)", translated)
    translated = translated.replace("created_at::date", "DATE(created_at)")
    translated = re.sub(r"\bSERIAL\b", "INT AUTO_INCREMENT", translated, flags=re.I)
    translated = re.sub(r"\bBOOLEAN\b", "TINYINT(1)", translated, flags=re.I)
    translated = re.sub(r"\bTRUE\b", "1", translated, flags=re.I)
    translated = re.sub(r"\bFALSE\b", "0", translated, flags=re.I)
    translated = translated.replace("TIMESTAMP WITH TIME ZONE", "TIMESTAMP")
    translated = translated.replace("SELECT FROM information_schema.tables", "SELECT 1 FROM information_schema.tables")
    translated = translated.replace("WHERE table_name =", "WHERE table_schema = DATABASE() AND table_name =")
    translated = re.sub(r"\bagent_server_config\s*\(\s*key\s*,", "agent_server_config (`key`,", translated, flags=re.I)
    translated = re.sub(r"\bWHERE\s+key\s*=", "WHERE `key` =", translated, flags=re.I)
    translated = re.sub(r"\bON\s+CONFLICT\s*\(\s*key\s*\)", "ON CONFLICT (`key`)", translated, flags=re.I)
    return translated


def _strip_returning(sql: str):
    match = re.search(r"\s+RETURNING\s+(.+?)\s*$", sql, flags=re.I | re.S)
    if not match:
        return sql, None
    return sql[: match.start()], match.group(1).strip()


def _extract_returning_table(sql: str) -> Optional[str]:
    insert_match = re.search(r"INSERT\s+INTO\s+(\w+)", sql, flags=re.I)
    if insert_match:
        return insert_match.group(1)
    update_match = re.search(r"UPDATE\s+(\w+)", sql, flags=re.I)
    if update_match:
        return update_match.group(1)
    return None


def _translate_on_conflict(sql: str) -> str:
    if "ON CONFLICT" not in sql.upper():
        return sql

    update_match = re.search(r"ON\s+CONFLICT\s*\([^)]+\)\s*DO\s+UPDATE\s+SET\s+(.+)$", sql, flags=re.I | re.S)
    if update_match:
        set_clause = update_match.group(1)
        set_clause = re.sub(r"EXCLUDED\.([a-zA-Z_][\w]*)", r"VALUES(\1)", set_clause)
        set_clause = re.sub(r"\b\w+\.daily_count\b", "daily_count", set_clause)
        return sql[: update_match.start()] + "ON DUPLICATE KEY UPDATE " + set_clause

    do_nothing_match = re.search(r"ON\s+CONFLICT(?:\s*\([^)]+\))?\s+DO\s+NOTHING", sql, flags=re.I)
    if do_nothing_match:
        insert_cols = re.search(r"INSERT\s+INTO\s+\w+\s*\(\s*([a-zA-Z_][\w]*)", sql, flags=re.I)
        noop_col = insert_cols.group(1) if insert_cols else "id"
        return sql[: do_nothing_match.start()] + f"ON DUPLICATE KEY UPDATE {noop_col} = {noop_col}"

    return sql


def _is_unsupported_pg_do_block(sql: str) -> bool:
    return sql.lstrip().upper().startswith("DO $$")


def _execute_add_column_if_missing(cursor, sql: str):
    match = re.match(
        r"\s*ALTER\s+TABLE\s+`?(\w+)`?\s+ADD\s+COLUMN\s+IF\s+NOT\s+EXISTS\s+`?(\w+)`?\s+(.+?)\s*;?\s*$",
        sql,
        flags=re.I | re.S,
    )
    if not match:
        return None

    table_name, column_name, column_definition = match.groups()
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.columns
        WHERE table_schema = DATABASE()
          AND table_name = %s
          AND column_name = %s
        """,
        (table_name, column_name),
    )
    row = cursor.fetchone()
    exists = bool(row[0] if not isinstance(row, dict) else next(iter(row.values())))
    if exists:
        return 0

    return cursor.execute(
        f"ALTER TABLE `{table_name}` ADD COLUMN `{column_name}` {column_definition}"
    )


def _last_param(params: Any):
    if isinstance(params, (list, tuple)) and params:
        return params[-1]
    return None


def _extract_where_id_param(sql: str, params: Any):
    if not isinstance(params, (list, tuple)):
        return None
    match = re.search(r"\bWHERE\s+id\s*=\s*%s\b", sql, flags=re.I)
    if not match:
        return None
    prefix = sql[: match.end()]
    param_index = prefix.count("%s") - 1
    if 0 <= param_index < len(params):
        return params[param_index]
    return None
