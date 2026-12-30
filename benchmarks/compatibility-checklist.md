# 三大 CLI 工具协议兼容性与常见踩坑清单

> 适用于任何兼容 Anthropic / OpenAI / Gemini 协议的自建或第三方 API 端点。

## 1. Claude Code
- **配置文件**：`~/.claude/settings.json`（`env.ANTHROPIC_BASE_URL` 与 `env.ANTHROPIC_AUTH_TOKEN`）
- **请求路径**：`POST /v1/messages?beta=true`
- **鉴权头**：`Authorization: Bearer <KEY>` 或 `x-api-key`
- **常见坑**：
  - `ANTHROPIC_BASE_URL` **必须填根域名，不要带 `/v1`**（否则会请求 `/v1/v1/messages` 报 404）；
  - 首次免登录需要在 `~/.claude.json` 补 `"hasCompletedOnboarding": true`。

## 2. Codex CLI
- **配置文件**：`~/.codex/config.toml` 与 `~/.codex/auth.json`
- **请求路径**：`POST /v1/responses`
- **关键参数**：`base_url = "https://<host>/v1"`、`wire_api = "responses"`、`requires_openai_auth = true`
- **常见坑**：
  - 仅支持 `/v1/chat/completions` 的旧端点会直接报错，必须支持 Responses 协议；
  - 部分前沿模型超过特定上下文长度（如 >272K）时计费会显著上涨，建议定期开新会话。

## 3. Antigravity (CLI & Desktop)
- **配置文件**：`~/.gemini/config/config.json`（权限建议 `0600`）
- **支持协议**：
  - `wireProtocol: "genai"` → `POST /v1beta/models/<model>:streamGenerateContent?alt=sse`
  - `wireProtocol: "openai"` → `POST /v1/chat/completions`
- **常见坑**：
  - `gateway.url` **不要带 `/v1` 或 `/v1beta`**；
  - 网关模式与 Google 官方账号登录互斥；
  - 桌面端仅在启动时读取配置，修改后需**完全重启桌面版**。
