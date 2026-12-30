# CLI Setup

One-command configuration and zero-dependency endpoint latency checks for **Claude Code**, **Codex CLI**, and **Antigravity / Gemini CLI**. Works with **any compatible `BASE_URL` and `API_KEY`**.

[简体中文](README.md) · **English**

[![tools: 3 CLIs](https://img.shields.io/badge/tools-Claude%20%7C%20Codex%20%7C%20AGY-1f2937)](benchmarks/compatibility-checklist.md) [![updated: weekly](https://img.shields.io/badge/benchmark-updated%20weekly-0e7490)](benchmarks/compatibility-checklist.md) [![license: MIT](https://img.shields.io/badge/license-MIT-15803d)](LICENSE)

> **Need a ready-to-test endpoint?** Sign in with GitHub at [clisetup.work](https://clisetup.work/?utm_source=github&utm_medium=readme&utm_campaign=clisetup-en&utm_content=intro) (pay-as-you-go, no expiration; eligible GitHub accounts can test with a small smoke-test balance).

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

## Endpoint Latency Check

```bash
python3 scripts/bench.py --base-url https://your-endpoint
python3 scripts/bench.py --base-url https://your-endpoint --api-key sk-your-key
```

See [benchmarks/compatibility-checklist.md](benchmarks/compatibility-checklist.md) for protocol paths, auth headers, and common configuration pitfalls.

## License

[MIT](LICENSE)
