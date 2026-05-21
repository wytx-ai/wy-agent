# WY-Agent MCP Server

This directory contains a generic MCP service for WY-Agent. It is intentionally free of domain-specific database logic so it can be used as an open-source starter service.

## Tools

- `get_server_info`: return service metadata and available tools.
- `echo`: return a message unchanged.
- `get_current_time`: return current time for an IANA timezone.
- `summarize_text`: return basic text statistics.
- `calculate`: safely evaluate simple numeric arithmetic.

## Run

```bash
python mcp_server/server.py
```

Default URL:

```text
http://127.0.0.1:8002/mcp/
```

## Environment

```env
MCP_SERVER_NAME=wy-agent-mcp
MCP_SERVER_URL=http://127.0.0.1:8002/mcp/
MCP_SERVER_HOST=0.0.0.0
MCP_SERVER_PORT=8002
MCP_WORKSPACE_DIR=./workspace
```
