# WY-Agent Frontend

WY-Agent is a Vue 3 + Vite frontend for a generic intelligent agent platform. It includes chat, agent marketplace, agent configuration, MCP server management, user management, and monitoring views.

## Stack

- Vue 3
- Vite
- Pinia
- Vue Router
- Axios
- Marked

## Development

```bash
cd vue-project
npm install
npm run dev
```

The development server defaults to `http://localhost:3000`.

## Build

```bash
npm run build
```

Static output is written to `dist/`.

## Backend Proxy

`vite.config.js` proxies API routes such as `/auth`, `/chat/`, `/agent-profiles`, `/mcp-servers`, `/skills`, `/prompts`, `/platform-config`, and `/admin/` to the backend at `http://127.0.0.1:8001`.

## Branding

Default app name and icons are configured in `src/constants/texts.js`.

- Platform name: `WY-Agent`
- Mark: `/wy-agent-mark.svg`
- Horizontal logo: `/wy-agent-logo.svg`
