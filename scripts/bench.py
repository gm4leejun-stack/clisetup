#!/usr/bin/env python3
"""Zero-dependency endpoint latency & protocol smoke checker for CLI tools."""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request


def probe(url: str, headers: dict[str, str] | None = None, timeout: float = 10.0) -> tuple[int, float, int]:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "clisetup-bench/1.0"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            return resp.status, time.perf_counter() - start, len(body)
    except urllib.error.HTTPError as exc:
        body = exc.read()
        return exc.code, time.perf_counter() - start, len(body)
    except Exception as exc:
        print(f"ERROR   {url}: {exc}", file=sys.stderr)
        return 0, time.perf_counter() - start, 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe latency and /v1/models compatibility of an API endpoint.")
    parser.add_argument("--base-url", required=True, help="Endpoint root URL, e.g. https://clisetup.work")
    parser.add_argument("--api-key", default="", help="Optional API key to test /v1/models auth")
    parser.add_argument("--timeout", type=float, default=10.0, help="Request timeout in seconds")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    print(f"Probing {base} ...")

    code, elapsed, size = probe(f"{base}/api/status", timeout=args.timeout)
    print(f"[status]   GET /api/status  -> HTTP {code}  {elapsed*1000:.0f} ms  ({size} B)")

    headers = {"User-Agent": "clisetup-bench/1.0"}
    if args.api_key:
        headers["Authorization"] = f"Bearer {args.api_key}"
    code, elapsed, size = probe(f"{base}/v1/models", headers=headers, timeout=args.timeout)
    print(f"[models]   GET /v1/models   -> HTTP {code}  {elapsed*1000:.0f} ms  ({size} B)")

    if args.api_key and code == 200:
        req = urllib.request.Request(f"{base}/v1/models", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=args.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
                models = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
                print(f"[count]    {len(models)} models returned")
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
