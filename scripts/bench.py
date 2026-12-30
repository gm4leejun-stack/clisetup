#!/usr/bin/env python3
"""Zero-dependency endpoint X-ray: latency, native protocol, downgrade & cache spot-check.

Checks:
1. Connectivity & TTFB latency (GET /api/status, GET /v1/models)
2. --verify:
   - Native wire protocol (/v1/messages, /v1/responses, :generateContent, /v1/chat/completions)
   - Returned model ID consistency + silent downgrade flag
   - Usage / token accounting honesty
   - 4 low-token capability & coding canaries (strict JSON, Python trace, char count, lipogram)
3. --check-cache (anthropic & responses):
   - Sends a repeated ~2.5K-token system prompt and checks whether prompt-cache read tokens
     are honestly exposed instead of silently stripped.

Note: Practical protocol & capability spot-check, not 100% cryptographic proof.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any


HINT_URL = "https://clisetup.work/?utm_source=cli_bench"
DOWNGRADE_HINTS = ("mini", "nano", "haiku", "flash-lite", "luna", "3.5", "3-5")


class Style:
    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def _w(self, code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.enabled else text

    def bold(self, s: str) -> str: return self._w("1", s)
    def dim(self, s: str) -> str: return self._w("2", s)
    def green(self, s: str) -> str: return self._w("32;1", s)
    def yellow(self, s: str) -> str: return self._w("33;1", s)
    def red(self, s: str) -> str: return self._w("31;1", s)
    def cyan(self, s: str) -> str: return self._w("36;1", s)


def print_fallback_hint(st: Style) -> None:
    print(
        st.cyan("Hint:")
        + f" Endpoint returned warnings/failures? Compare live status & get a GitHub-verified test key at {HINT_URL}"
    )


def http_request(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    payload: dict[str, Any] | None = None,
    timeout: float = 20.0,
) -> tuple[int, float, bytes]:
    hdrs = {"User-Agent": "clisetup-bench/2.1"}
    if headers:
        hdrs.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, time.perf_counter() - start, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, time.perf_counter() - start, exc.read()
    except Exception as exc:
        print(f"ERROR   {url}: {exc}", file=sys.stderr)
        return 0, time.perf_counter() - start, b""


def detect_protocol(model: str, explicit: str) -> str:
    if explicit != "auto":
        return explicit
    m = model.lower()
    if "claude" in m:
        return "anthropic"
    if "gemini" in m:
        return "gemini"
    return "responses"


def call_model(
    base: str,
    protocol: str,
    model: str,
    api_key: str,
    prompt: str,
    system_prompt: str | None = None,
    cache_system: bool = False,
    timeout: float = 30.0,
) -> dict[str, Any]:
    if protocol == "anthropic":
        url = f"{base}/v1/messages"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        }
        payload: dict[str, Any] = {
            "model": model,
            "max_tokens": 256,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            if cache_system:
                payload["system"] = [
                    {"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}
                ]
            else:
                payload["system"] = system_prompt
    elif protocol == "responses":
        url = f"{base}/v1/responses"
        headers = {"Authorization": f"Bearer {api_key}"}
        payload = {"model": model, "input": prompt, "max_output_tokens": 256}
        if system_prompt:
            payload["instructions"] = system_prompt
    elif protocol == "chat":
        url = f"{base}/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}"}
        msgs = []
        if system_prompt:
            msgs.append({"role": "system", "content": system_prompt})
        msgs.append({"role": "user", "content": prompt})
        payload = {"model": model, "messages": msgs, "max_tokens": 256}
    elif protocol == "gemini":
        url = f"{base}/v1beta/models/{model}:generateContent"
        headers = {"Authorization": f"Bearer {api_key}", "x-goog-api-key": api_key}
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}
    else:
        raise ValueError(f"Unsupported protocol: {protocol}")

    code, elapsed, raw = http_request(url, method="POST", headers=headers, payload=payload, timeout=timeout)
    parsed: dict[str, Any] = {}
    if raw:
        try:
            parsed = json.loads(raw.decode("utf-8", errors="replace"))
        except Exception:
            pass
    return {
        "status": code,
        "elapsed": elapsed,
        "data": parsed,
        "raw_preview": raw[:240].decode("utf-8", errors="replace"),
    }


def extract_text_and_meta(protocol: str, data: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    text = ""
    returned_model = str(data.get("model") or data.get("modelVersion") or "")
    usage = data.get("usage") or data.get("usageMetadata") or {}

    if protocol == "anthropic":
        for block in data.get("content", []) if isinstance(data.get("content"), list) else []:
            if isinstance(block, dict) and block.get("type") == "text":
                text += block.get("text", "")
    elif protocol == "responses":
        if isinstance(data.get("output_text"), str):
            text = data["output_text"]
        else:
            for item in data.get("output", []) if isinstance(data.get("output"), list) else []:
                if isinstance(item, dict):
                    for c in item.get("content", []) if isinstance(item.get("content"), list) else []:
                        if isinstance(c, dict) and c.get("type") in ("output_text", "text"):
                            text += c.get("text", "")
    elif protocol == "chat":
        choices = data.get("choices") or []
        if choices and isinstance(choices[0], dict):
            msg = choices[0].get("message") or {}
            text = str(msg.get("content") or "")
    elif protocol == "gemini":
        cands = data.get("candidates") or []
        if cands and isinstance(cands[0], dict):
            parts = ((cands[0].get("content") or {}).get("parts")) or []
            text = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))

    return text.strip(), returned_model, usage if isinstance(usage, dict) else {}


def extract_usage_counts(usage: dict[str, Any]) -> tuple[int, int]:
    in_tok = int(
        usage.get("input_tokens")
        or usage.get("prompt_tokens")
        or usage.get("promptTokenCount")
        or 0
    )
    out_tok = int(
        usage.get("output_tokens")
        or usage.get("completion_tokens")
        or usage.get("candidatesTokenCount")
        or 0
    )
    return in_tok, out_tok


def run_verify(
    base: str,
    api_key: str,
    model: str,
    protocol: str,
    check_cache: bool,
    timeout: float,
    st: Style,
) -> int:
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    bar = "=" * 72
    thin = "-" * 72
    print(f"\n{st.bold(bar)}")
    print(st.bold("  clisetup Endpoint X-Ray  |  Protocol, Downgrade & Cache Spot-Check"))
    print(f"{st.bold(bar)}")
    print(f"  Target   : {base}")
    print(f"  Model    : {model}   |   Protocol : {protocol}")
    print(f"  Time     : {now_str}   |   Privacy  : Local-only (stdlib, zero upload)")
    print(f"  Scope    : Practical spot-check (not 100% cryptographic proof)")
    print(thin)

    score_pass = 0
    score_warn = 0
    score_fail = 0
    latencies_ms: list[float] = []

    def badge(level: str) -> str:
        if level == "PASS":
            return st.green("[PASS]")
        if level == "INFO":
            return st.cyan("[INFO]")
        if level == "WARN":
            return st.yellow("[WARN]")
        return st.red("[FAIL]")

    def record(level: str, name: str, detail: str, ms: float | None = None) -> None:
        nonlocal score_pass, score_warn, score_fail
        if level == "PASS":
            score_pass += 1
        elif level == "INFO":
            pass
        elif level == "WARN":
            score_warn += 1
        else:
            score_fail += 1
        if ms is not None:
            latencies_ms.append(ms)
            ms_str = f"{ms:6.0f}ms"
        else:
            ms_str = "       -"
        print(f"  {badge(level)} {name:<19s} {st.dim(ms_str)}  {detail}")

    def finish() -> int:
        print(thin)
        avg_str = f"{sum(latencies_ms)/len(latencies_ms):.0f} ms" if latencies_ms else "n/a"
        if score_fail > 0:
            verdict = st.red("FAIL — Protocol or capability check failed")
        elif score_warn > 0:
            verdict = st.yellow("SUSPECT — Warnings detected (inspect model ID / cache / canaries)")
        else:
            verdict = st.green("PASS — All protocol, honesty & capability checks green")
        print(f"  Verdict  : {verdict}")
        print(f"  Summary  : PASS={score_pass}  WARN={score_warn}  FAIL={score_fail}  |  Avg Latency: {avg_str}")
        print(f"{st.bold(bar)}\n")
        if score_fail > 0 or score_warn > 0:
            print_fallback_hint(st)
        return 0 if score_fail == 0 else 1

    # Probe 1: Native protocol + strict JSON + model ID & usage honesty
    p1 = (
        'Return ONLY a single-line valid JSON object with keys "ok" (boolean true) '
        'and "sum" (integer 17+25). No markdown, no extra words.'
    )
    r1 = call_model(base, protocol, model, api_key, p1, timeout=timeout)
    if r1["status"] != 200:
        record("FAIL", "native-protocol", f"HTTP {r1['status']} {r1['raw_preview']}", r1["elapsed"] * 1000)
        return finish()

    text1, ret_model, usage1 = extract_text_and_meta(protocol, r1["data"])
    record("PASS", "native-protocol", f"HTTP 200 on native {protocol} wire path", r1["elapsed"] * 1000)

    if ret_model:
        req_norm = model.lower().replace(".", "-")
        ret_norm = ret_model.lower().replace(".", "-")
        if req_norm in ret_norm or ret_norm in req_norm:
            record("PASS", "model-id-match", f"requested={model} -> returned={ret_model}")
        else:
            suspicious = any(h in ret_norm and h not in req_norm for h in DOWNGRADE_HINTS)
            if suspicious:
                record("FAIL", "model-id-match", f"possible downgrade! requested={model}, returned={ret_model}")
            else:
                record("WARN", "model-id-match", f"mismatch: requested={model}, returned={ret_model}")
    elif protocol == "gemini":
        record("INFO", "model-id-match", "gemini response omitted optional modelVersion field")
    else:
        record("WARN", "model-id-match", "endpoint omitted model identifier field")

    in_tok, out_tok = extract_usage_counts(usage1)
    if usage1 and (in_tok > 0 or out_tok > 0):
        record("PASS", "usage-honesty", f"in={in_tok}, out={out_tok} tokens")
    elif usage1:
        record("WARN", "usage-honesty", f"usage object present but zeroed ({list(usage1.keys())[:4]})")
    else:
        record("WARN", "usage-honesty", "missing usage metadata (billing/cache transparency risk)")

    try:
        cleaned = text1.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        obj = json.loads(cleaned)
        if obj.get("ok") is True and obj.get("sum") == 42 and not text1.startswith("```"):
            record("PASS", "strict-json-canary", f"exact JSON: {text1}")
        elif obj.get("ok") is True and obj.get("sum") == 42:
            record("WARN", "strict-json-canary", f"valid JSON but wrapped in markdown fence: {text1[:50]}")
        else:
            record("FAIL", "strict-json-canary", f"unexpected JSON content: {text1[:70]}")
    except Exception:
        record("FAIL", "strict-json-canary", f"invalid JSON: {text1[:70]}")

    # Probe 2: Deterministic Python reference vs slice-copy coding trace canary
    p2 = (
        "What exact integer does this Python snippet print? Reply with digits only, no explanation.\n"
        "a = [1, 2, 3]\n"
        "b = a[:]\n"
        "c = a\n"
        "c.append(4)\n"
        "b[0] = 9\n"
        "print(sum(a) * 10 + sum(b))"
    )
    r2 = call_model(base, protocol, model, api_key, p2, timeout=timeout)
    if r2["status"] == 200:
        t2, _, _ = extract_text_and_meta(protocol, r2["data"])
        digits = t2.strip().strip("`").strip()
        if digits == "114":
            record("PASS", "code-trace-canary", "exact output: 114", r2["elapsed"] * 1000)
        else:
            record("FAIL", "code-trace-canary", f"expected '114', got '{t2[:50]}'", r2["elapsed"] * 1000)
    else:
        record("FAIL", "code-trace-canary", f"HTTP {r2['status']}", r2["elapsed"] * 1000)

    # Probe 3: Character counting / tokenizer awareness canary
    p3 = (
        "Count how many times the letter 'r' appears in the word 'strawberry' "
        "and in 'raspberry'. Reply strictly as: A,B (digits only, no explanation)."
    )
    r3 = call_model(base, protocol, model, api_key, p3, timeout=timeout)
    if r3["status"] == 200:
        t3, _, _ = extract_text_and_meta(protocol, r3["data"])
        normalized = t3.replace(" ", "")
        if normalized == "3,3":
            record("PASS", "counting-canary", f"exact match: {t3}", r3["elapsed"] * 1000)
        else:
            record("WARN", "counting-canary", f"expected '3,3', got '{t3[:40]}'", r3["elapsed"] * 1000)
    else:
        record("FAIL", "counting-canary", f"HTTP {r3['status']}", r3["elapsed"] * 1000)

    # Probe 4: Multi-constraint instruction canary (no forbidden letter + exact word count)
    p4 = (
        "Write exactly 5 English words describing a sunrise. "
        "Forbidden letter: do not use the letter 'e' or 'E'. Output only the 5 words."
    )
    r4 = call_model(base, protocol, model, api_key, p4, timeout=timeout)
    if r4["status"] == 200:
        t4, _, _ = extract_text_and_meta(protocol, r4["data"])
        words = [w for w in t4.strip(" .!?,;:\"'").split() if w]
        has_e = "e" in t4.lower()
        if len(words) == 5 and not has_e:
            record("PASS", "constraint-canary", f"'{t4}'", r4["elapsed"] * 1000)
        else:
            record("FAIL", "constraint-canary", f"words={len(words)}, has_e={has_e}, output='{t4[:50]}'", r4["elapsed"] * 1000)
    else:
        record("FAIL", "constraint-canary", f"HTTP {r4['status']}", r4["elapsed"] * 1000)

    # Optional Probe 5: Prompt Caching honesty check (Anthropic & OpenAI Responses)
    if check_cache and protocol in ("anthropic", "responses"):
        big_sys = ("Reference specification block for prompt cache verification. " * 360).strip()
        c1 = call_model(base, protocol, model, api_key, "Reply OK.", system_prompt=big_sys, cache_system=True, timeout=timeout)
        c2 = call_model(base, protocol, model, api_key, "Reply OK.", system_prompt=big_sys, cache_system=True, timeout=timeout)
        if c1["status"] == 200 and c2["status"] == 200:
            _, _, u1 = extract_text_and_meta(protocol, c1["data"])
            _, _, u2 = extract_text_and_meta(protocol, c2["data"])
            if protocol == "anthropic":
                created = int(u1.get("cache_creation_input_tokens") or 0)
                read = int(u2.get("cache_read_input_tokens") or 0)
                denom = read + int(u2.get("input_tokens") or 0) + int(u2.get("cache_creation_input_tokens") or 0)
                ratio = f" ({read * 100 / denom:.0f}% hit)" if denom > 0 and read > 0 else ""
                if read > 0:
                    record("PASS", "prompt-cache", f"created={created}, read={read}{ratio}", c2["elapsed"] * 1000)
                elif created > 0:
                    record("WARN", "prompt-cache", f"created={created} but 2nd call read=0 (routing may vary)", c2["elapsed"] * 1000)
                else:
                    record("WARN", "prompt-cache", "no cache tokens reported (unsupported or stripped)", c2["elapsed"] * 1000)
            else:
                details2 = u2.get("input_tokens_details") or {}
                cached = int(details2.get("cached_tokens") or 0) if isinstance(details2, dict) else 0
                in2 = int(u2.get("input_tokens") or 0)
                ratio = f" ({cached * 100 / in2:.0f}% hit)" if in2 > 0 and cached > 0 else ""
                if cached > 0:
                    record("PASS", "prompt-cache", f"cached_tokens={cached}/{in2}{ratio}", c2["elapsed"] * 1000)
                else:
                    record("WARN", "prompt-cache", f"cached_tokens=0 (in={in2}; unsupported, cold, or stripped)", c2["elapsed"] * 1000)
        else:
            record("FAIL", "prompt-cache", f"HTTP {c1['status']}/{c2['status']}")

    return finish()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Zero-dependency endpoint X-ray: latency, native protocol, downgrade & cache spot-check."
    )
    parser.add_argument("--base-url", required=True, help="Endpoint root URL, e.g. https://clisetup.work")
    parser.add_argument("--api-key", default="", help="API key for /v1/models and --verify probes")
    parser.add_argument("--verify", action="store_true", help="Run protocol, honesty & capability spot-check")
    parser.add_argument("--model", default="", help="Model ID to verify (required with --verify)")
    parser.add_argument(
        "--protocol",
        choices=["auto", "anthropic", "responses", "chat", "gemini"],
        default="auto",
        help="Wire protocol to test with --verify (default: auto-detect from model name)",
    )
    parser.add_argument(
        "--check-cache",
        action="store_true",
        help="Send a repeated ~2.5K-token system prompt to verify Prompt Caching tokens (anthropic & responses)",
    )
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI color output")
    parser.add_argument("--timeout", type=float, default=20.0, help="Request timeout in seconds")
    args = parser.parse_args()

    use_color = (not args.no_color) and sys.stdout.isatty() and ("NO_COLOR" not in os.environ)
    st = Style(use_color)

    base = args.base_url.rstrip("/")
    print(f"Probing {base} ...")

    status_code, elapsed, body = http_request(f"{base}/api/status", timeout=args.timeout)
    print(f"[status]   GET /api/status  -> HTTP {status_code}  {elapsed*1000:.0f} ms  ({len(body)} B)")

    headers = {"Authorization": f"Bearer {args.api_key}"} if args.api_key else {}
    models_code, elapsed, body = http_request(f"{base}/v1/models", headers=headers, timeout=args.timeout)
    print(f"[models]   GET /v1/models   -> HTTP {models_code}  {elapsed*1000:.0f} ms  ({len(body)} B)")

    if args.api_key and models_code == 200:
        try:
            data = json.loads(body.decode("utf-8", errors="replace"))
            models = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
            print(f"[count]    {len(models)} models returned")
        except Exception:
            pass

    if args.verify:
        if not args.api_key or not args.model:
            print("Error: --verify requires both --api-key and --model.", file=sys.stderr)
            return 2
        proto = detect_protocol(args.model, args.protocol)
        return run_verify(base, args.api_key, args.model, proto, args.check_cache, args.timeout, st)

    has_probe_error = (
        status_code == 0
        or status_code >= 500
        or models_code == 0
        or models_code >= 500
        or (bool(args.api_key) and models_code != 200)
    )
    if has_probe_error:
        print_fallback_hint(st)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
