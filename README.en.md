# CLI Setup

One-command configuration plus a zero-dependency **latency & model authenticity spot-check** for **Claude Code**, **Codex CLI**, and **Antigravity / Gemini CLI**. Works with **any compatible `BASE_URL` and `API_KEY`**.

[简体中文](README.md) · **English**

[![tools: 3 CLIs](https://img.shields.io/badge/tools-Claude%20%7C%20Codex%20%7C%20AGY-1f2937)](benchmarks/compatibility-checklist.md) [![verify: built-in](https://img.shields.io/badge/verify-protocol%20%2B%20canary-0e7490)](#latency--authenticity-spot-check) [![license: MIT](https://img.shields.io/badge/license-MIT-15803d)](LICENSE) [![updated: weekly](https://img.shields.io/badge/updated-weekly-0369a1)](https://github.com/gm4leejun-stack/clisetup/actions/workflows/weekly-bench.yml)

> **Need a ready-to-test endpoint?**
> [Live 7-Day Uptime →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup-en&utm_content=live_status) · [Prompt Caching Proof →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup-en&utm_content=cache_proof) · [One-Line Setup Generator →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup-en&utm_content=cmd_gen) · [Get GitHub Test Key →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup-en&utm_content=get_key)
>
> *(Pay-as-you-go, no expiration; eligible GitHub accounts can test with a small smoke-test balance.)*

## Latency & Authenticity Spot-Check

Detect downgraded models, broken native protocols, missing usage metadata, and stripped prompt caching:

> **Privacy & Key Safety**
> - **100% local, zero proxy, no logging**: `scripts/bench.py` uses Python stdlib only. Your `API_KEY` is sent solely to your own `--base-url` and is never stored or forwarded.
> - **Least-privilege tip**: Use a temporary sub-key (e.g. `$0.1` cap, 1-hour expiry) for verification and revoke it right after.

```bash
# Latency & connectivity only
python3 scripts/bench.py --base-url https://your-endpoint

# Full protocol + model ID + 4 coding/capability canaries + Prompt Caching check
python3 scripts/bench.py --base-url https://your-endpoint --api-key sk-your-key --model gpt-6.3-astra --verify --check-cache

# Verify Claude native /v1/messages + Anthropic cache_read_input_tokens
python3 scripts/bench.py --base-url https://your-endpoint --api-key sk-your-key --model claude-sonnet-5.6 --verify --check-cache
```

*Note: This is a practical protocol & capability spot-check, not 100% cryptographic proof.*

## Supported CLIs & Live Verification

| Tool | Config File | Required Wire Path | Live Status & Full Verification |
| :--- | :--- | :--- | :--- |
| **Claude Code** | `~/.claude/settings.json` | `POST /v1/messages` | [Live 7-day uptime & cache proof →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup-en&utm_content=table_claude) |
| **Codex CLI** | `~/.codex/config.toml` | `POST /v1/responses` | [Live 7-day uptime & setup cmd →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup-en&utm_content=table_codex) |
| **Antigravity** | `~/.gemini/config/config.json` | `POST /v1beta/models/*:streamGenerateContent` | [Live 7-day uptime & setup cmd →](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup-en&utm_content=table_agy) |

## Quick Setup (macOS / Linux)

```bash
# Claude Code
curl -fsSL https://clisetup.work/setup.sh | GW_BASE_URL="https://your-endpoint" GW_KEY="sk-your-key" sh -s -- claude

# Codex CLI
curl -fsSL https://clisetup.work/setup.sh | GW_BASE_URL="https://your-endpoint" GW_KEY="sk-your-key" sh -s -- codex

# Antigravity (CLI + Desktop)
curl -fsSL https://clisetup.work/setup.sh | GW_BASE_URL="https://your-endpoint" GW_KEY="sk-your-key" sh -s -- agy

# Restore backup anytime
curl -fsSL https://clisetup.work/setup.sh | sh -s -- restore claude
```

See [benchmarks/compatibility-checklist.md](benchmarks/compatibility-checklist.md) for protocol paths, auth headers, and common configuration pitfalls.

## License

[MIT](LICENSE)
