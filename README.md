# CLI Setup

一条命令配置 **Claude Code**、**Codex CLI** 与 **Antigravity / Gemini CLI**，附带零依赖的 **端点测速 + 开源验真自检脚本**。支持填入**任意兼容的 `BASE_URL` 与 `API_KEY`**。

**简体中文** · [English](README.en.md)

[![tools: 3 CLIs](https://img.shields.io/badge/tools-Claude%20%7C%20Codex%20%7C%20AGY-1f2937)](benchmarks/compatibility-checklist.md) [![verify: built-in](https://img.shields.io/badge/verify-protocol%20%2B%20canary-0e7490)](#测速与开源验真自检脚本) [![license: MIT](https://img.shields.io/badge/license-MIT-15803d)](LICENSE) [![updated: weekly](https://img.shields.io/badge/updated-weekly-0369a1)](https://github.com/gm4leejun-stack/clisetup/actions/workflows/weekly-bench.yml)

> **在找稳定可直连的测试端点？**
> [查看近 7 天实时可用率 →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=live_status) · [查看 Prompt Caching 实测记录 →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=cache_proof) · [生成我的一键接入命令 →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=cmd_gen) · [GitHub 登录领测试 Key →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=get_key)
>
> *(按量充值、不过期；符合条件的老 GitHub 账号可领小额冒烟测试额，先自己跑一遍测速与验真再决定。)*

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
3. **4 道低 Token 能力与代码探针**：严格 JSON、Python 引用/切片代码追踪、字符计数、多约束禁字母输出，快速筛出静默降智或小模型偷路由；
4. **Prompt Caching 诚实度抽检**（可选 `--check-cache`）：支持 **Anthropic (`cache_read_input_tokens`)** 与 **OpenAI Responses (`cached_tokens`)**，连发两次 ~2.5K tokens 重复系统提示词，直接算出缓存命中率。

> **隐私与 Key 安全说明**
> - **100% 本地运行、不扫盘、零上传、不落盘**：`scripts/bench.py` 仅使用 Python 标准库，你的 `API_KEY` 只会直发给你指定的 `--base-url`，绝不经过第三方服务器，也不会写入日志或磁盘。
> - **最小权限建议**：强烈建议在服务端生成一个**限额 `$0.1`、1 小时过期**的临时子 Key 跑验真，测完直接吊销即可。

```bash
# 仅测连通与延迟（0 Token）
python3 scripts/bench.py --base-url https://你的端点域名

# 体检 GPT-6.3 Astra（自动走 /v1/responses + 检测缓存命中）
python3 scripts/bench.py --base-url https://你的端点域名 --api-key sk-你的Key --model gpt-6.3-astra --verify --check-cache

# 体检 Claude Sonnet 5.6（自动走 /v1/messages + 检测 Prompt Caching）
python3 scripts/bench.py --base-url https://你的端点域名 --api-key sk-你的Key --model claude-sonnet-5.6 --verify --check-cache
```

#### 体检报告输出示例（支持直接截图核对）

```text
========================================================================
  clisetup Endpoint X-Ray  |  Protocol, Downgrade & Cache Spot-Check
========================================================================
  Target   : https://your-endpoint
  Model    : claude-sonnet-5.6   |   Protocol : anthropic
  Time     : 2026-12-30 09:20 UTC   |   Privacy  : Local-only (stdlib, zero upload)
  Scope    : Practical spot-check (not 100% cryptographic proof)
------------------------------------------------------------------------
  [PASS] native-protocol       842ms  HTTP 200 on native anthropic wire path
  [PASS] model-id-match            -  requested=claude-sonnet-5.6 -> returned=claude-sonnet-5-6
  [PASS] usage-honesty             -  in=41, out=16 tokens
  [PASS] strict-json-canary        -  exact JSON: {"ok": true, "sum": 42}
  [PASS] code-trace-canary     790ms  exact output: 114
  [PASS] counting-canary       712ms  exact match: 3,3
  [PASS] constraint-canary     805ms  'Bright gold dawns across hills'
  [PASS] prompt-cache          688ms  created=2524, read=2524 (99% hit)
------------------------------------------------------------------------
  Verdict  : PASS — All protocol, honesty & capability checks green
  Summary  : PASS=8  WARN=0  FAIL=0  |  Avg Latency: 767 ms
========================================================================
```

> *客观说明：本脚本属于**协议与能力抽检**，能有效识别套壳、明显降级与吞缓存，但不等同于 100% 密码学防伪。*

<!-- BENCH_SNAPSHOT_START -->
### 参考快照（2026-12-30 · GitHub Runner 0-Token 探测）

| 端点 | 检测项 | HTTP 状态 | 实测 TTFB | 实时稳定率 & 完整验真记录 |
| :--- | :--- | :-: | :-: | :--- |
| `https://clisetup.work` | `/api/status` | `200` | `923 ms` | [查看近 7 天波动与缓存命中实测 →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=table_snapshot) |
| `https://clisetup.work` | `/v1/models`（无 Key） | `401` | `630 ms` | [查看近 7 天波动与缓存命中实测 →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=table_snapshot) |

*注：以上为每周 GitHub Actions（0-Token 纯代码连通探测）自动刷新的海外 Runner 参考快照；国内各地区运营商网络波动不同，建议用 `scripts/bench.py` 本机实测或在站点查看实时状态。*
<!-- BENCH_SNAPSHOT_END -->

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

| 工具 | 关键配置文件 | 必需协议路径 | 常见翻车点 | 在线配置 & 实时测试 |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | `~/.claude/settings.json` | `POST /v1/messages` | `ANTHROPIC_BASE_URL` **不要带 `/v1`** | [看完整验真 & 一键命令 →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=table_claude) |
| **Codex CLI** | `~/.codex/config.toml` | `POST /v1/responses` | 需 `wire_api = "responses"` | [看完整验真 & 一键命令 →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=table_codex) |
| **Antigravity** | `~/.gemini/config/config.json` | `POST /v1beta/models/*:streamGenerateContent` | 网关模式与官方 Google 登录互斥，桌面版需重启 | [看完整验真 & 一键命令 →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup&utm_content=table_agy) |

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
