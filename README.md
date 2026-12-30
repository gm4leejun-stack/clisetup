# CLI Setup

一条命令配置 **Claude Code**、**Codex CLI** 与 **Antigravity / Gemini CLI**，附带零依赖的 **端点测速 + 开源验真自检脚本**。支持填入**任意兼容的 `BASE_URL` 与 `API_KEY`**。

**简体中文** · [English](README.en.md)

[![tools: 3 CLIs](https://img.shields.io/badge/tools-Claude%20%7C%20Codex%20%7C%20AGY-1f2937)](benchmarks/compatibility-checklist.md) [![verify: built-in](https://img.shields.io/badge/verify-protocol%20%2B%20canary-0e7490)](#测速与开源验真自检脚本) [![license: MIT](https://img.shields.io/badge/license-MIT-15803d)](LICENSE)

> **还没有稳定测试端点？** 可以在 [clisetup.work](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=intro) 使用 GitHub 账号一键登录（按量充值、不过期；符合条件的老 GitHub 账号可领小额冒烟测试额，先自己跑一遍测速与验真再决定）。

---

## 快捷入口

- [测速与开源验真自检脚本（核心）](#测速与开源验真自检脚本)
- [一条命令接入（带自动备份与一键还原）](#一条命令接入)
- [三大 CLI 协议与常见踩坑清单](benchmarks/compatibility-checklist.md)
- [常见问题 FAQ](#常见问题)

---

## 测速与开源验真自检脚本

怕端点**套壳、降智、吞缓存、乱报模型名**？仓库内置零依赖 Python 脚本 [`scripts/bench.py`](scripts/bench.py)，一键做 4 项检查：

1. **连通与延迟（TTFB）**：检测 `/api/status` 与 `/v1/models` 响应；
2. **原生协议与模型名一致性**：实发原生 `messages` / `responses` / `generateContent` 请求，核对返回 `model` 字段与 `usage` 是否缺失；
3. **3 道低 Token 能力探针**：严格 JSON、字符计数、多约束禁字母输出，快速筛出明显降智或小模型冒充；
4. **Prompt Caching 诚实度抽检**（可选 `--check-cache`）：连发两次重复系统提示词，核验 Anthropic `cache_read_input_tokens` 是否如实返回。

```bash
# 仅测连通与延迟
python3 scripts/bench.py --base-url https://你的端点域名

# 完整验真自检（自动按模型名选原生协议）
python3 scripts/bench.py --base-url https://你的端点域名 --api-key sk-你的Key --model claude-sonnet-4-5 --verify

# 顺便检测 Prompt Caching 是否被吞
python3 scripts/bench.py --base-url https://你的端点域名 --api-key sk-你的Key --model claude-sonnet-4-5 --verify --check-cache
```

> *客观说明：本脚本属于**协议与能力抽检**，能有效识别套壳、明显降级与吞缓存，但不等同于 100% 密码学防伪。*

### 参考快照（2026-12-30）

| 端点 | 检测项 | HTTP 状态 | 实测 TTFB | 备注 |
| :--- | :--- | :-: | :-: | :--- |
| `https://clisetup.work` | `/api/status` | `200` | `1.13s` | 单次探测快照，含 TLS 握手；欢迎 PR 提交其他兼容端点实测对比 |

*注：国内各地区运营商网络波动不同，建议用 `scripts/bench.py` 在你本机实测为准。*

---

## 一条命令接入

脚本自动备份原配置并无损合并字段，支持随时 `restore` 还原。你可以把 `GW_BASE_URL` 换成**你自己已有的任意兼容端点**。

### macOS / Linux

```bash
# 1. Claude Code
curl -fsSL https://clisetup.work/setup.sh | GW_BASE_URL="https://你的端点域名" GW_KEY="sk-你的Key" sh -s -- claude

# 2. Codex CLI
curl -fsSL https://clisetup.work/setup.sh | GW_BASE_URL="https://你的端点域名" GW_KEY="sk-你的Key" sh -s -- codex

# 3. Antigravity (CLI + Desktop)
curl -fsSL https://clisetup.work/setup.sh | GW_BASE_URL="https://你的端点域名" GW_KEY="sk-你的Key" sh -s -- agy

# 随时还原原配置
curl -fsSL https://clisetup.work/setup.sh | sh -s -- restore claude
```

### Windows PowerShell

```powershell
$env:GW_BASE_URL = "https://你的端点域名"
$env:GW_KEY = "sk-你的Key"
irm https://clisetup.work/setup.ps1 | iex
```

*(若不传 `GW_BASE_URL`，默认使用 `https://clisetup.work` — [前往获取 Key →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=quickstart))*

---

## 协议兼容性与实测要点速览

| 工具 | 关键配置文件 | 必需协议路径 | 常见翻车点 |
| :--- | :--- | :--- | :--- |
| **Claude Code** | `~/.claude/settings.json` | `POST /v1/messages` | `ANTHROPIC_BASE_URL` **不要带 `/v1`** |
| **Codex CLI** | `~/.codex/config.toml` | `POST /v1/responses` | 需 `wire_api = "responses"` |
| **Antigravity** | `~/.gemini/config/config.json` | `POST /v1beta/models/*:streamGenerateContent` | 网关模式与官方 Google 登录互斥，桌面版需重启 |

完整字段说明、鉴权头要求及长上下文计费倍率提醒 → [查看完整清单](benchmarks/compatibility-checklist.md)

---

## 常见问题

**1. 一定要用 `clisetup.work` 吗？**  
不需要。本仓库的 `scripts/bench.py` 和配置说明完全中立，支持任意兼容端点。`clisetup.work` 仅提供一个免邮箱、GitHub 登录即用的直连测试入口 → [点此前往](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=faq)。

**2. 为什么配完 Claude Code 报 404？**  
90% 是 `ANTHROPIC_BASE_URL` 末尾多写了 `/v1`，或者客户端未跳过首次引导（需在 `~/.claude.json` 补 `"hasCompletedOnboarding": true`）。

**3. 为什么长上下文突然消耗很快？**  
部分前沿模型超过特定上下文阈值（如 >272K tokens）会触发阶梯/翻倍计费，建议在大仓库会话里定期清理上下文或切换小模型总结。

---

## License

[MIT](LICENSE)
