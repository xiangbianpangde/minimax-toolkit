#!/usr/bin/env python3
"""minimax.py - zero-dependency CLI for the MiniMax chat API (default model: MiniMax-M3).

Usage:
  python minimax.py "prompt"
  python minimax.py -s "you are a translator" "translate this ..."
  python minimax.py -i screenshot.png "what's in this image?"
  python minimax.py -f main.py "find bugs in this file"
  cat log.txt | python minimax.py --stdin "summarize this log"

Options:
  -m MODEL        model name (default MiniMax-M3, or env MINIMAX_MODEL)
  -b BASE_URL     API base (default env MINIMAX_BASE_URL, else https://api.minimaxi.com/v1)
  -t TEMPERATURE  sampling temperature
  --max-tokens N  completion cap (default 8192)
  --raw           keep <think>...</think> blocks in the output
  --stdin         append stdin as extra context

Environment:
  MINIMAX_API_KEY   required; this script only ever reads the key from the env.
  MINIMAX_BASE_URL  optional. China platform:         https://api.minimaxi.com/v1
                    International platform:           https://api.minimax.io/v1

Notes:
  * Keys are platform-bound: a key issued by one platform gets 401 on the other
    (e.g. Coding Plan keys only work on api.minimaxi.com). On a 401 or network
    error this script retries the sibling platform once and tells you on stderr
    which one worked.
  * The answer goes to stdout; timing/token usage goes to stderr, so stdout
    stays clean for piping.
"""
import argparse
import base64
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.request

SIBLING = {
    "https://api.minimaxi.com/v1": "https://api.minimax.io/v1",
    "https://api.minimax.io/v1": "https://api.minimaxi.com/v1",
}


def post(base, key, body):
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser(description="Query MiniMax models (multimodal).")
    ap.add_argument("prompt")
    ap.add_argument("-s", "--system", help="system prompt")
    ap.add_argument("-m", "--model", default=os.environ.get("MINIMAX_MODEL", "MiniMax-M3"))
    ap.add_argument("-b", "--base-url",
                    default=os.environ.get("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1"))
    ap.add_argument("-i", "--image", action="append", default=[],
                    help="image file to attach (repeatable)")
    ap.add_argument("-f", "--file", action="append", default=[],
                    help="text file appended as context (repeatable)")
    ap.add_argument("-t", "--temperature", type=float)
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--raw", action="store_true", help="keep <think> blocks in output")
    ap.add_argument("--stdin", action="store_true", help="append stdin as context")
    a = ap.parse_args()

    key = os.environ.get("MINIMAX_API_KEY")
    if not key:
        sys.exit("MINIMAX_API_KEY not set")

    text = a.prompt
    for p in a.file:
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            text += f"\n\n--- file: {os.path.basename(p)} ---\n{fh.read()}"
    if a.stdin:
        data = sys.stdin.read().strip()
        if data:
            text += f"\n\n--- stdin ---\n{data}"

    if a.image:
        content = [{"type": "text", "text": text}]
        for p in a.image:
            mime = mimetypes.guess_type(p)[0] or "image/png"
            with open(p, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode()
            content.append({"type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{b64}"}})
    else:
        content = text

    messages = []
    if a.system:
        messages.append({"role": "system", "content": a.system})
    messages.append({"role": "user", "content": content})

    body = {"model": a.model, "messages": messages, "max_tokens": a.max_tokens}
    if a.temperature is not None:
        body["temperature"] = a.temperature

    base = a.base_url.rstrip("/")
    bases = [base] + ([SIBLING[base]] if base in SIBLING else [])
    resp = dt = None
    for idx, b in enumerate(bases):
        try:
            t0 = time.time()
            resp = post(b, key, body)
            dt = time.time() - t0
            if idx:
                print(f"note: switched to {b} after {bases[0]} failed; "
                      f"set MINIMAX_BASE_URL={b} to skip the retry.", file=sys.stderr)
            break
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code} from {b}: {e.read().decode(errors='replace')[:800]}"
            retry = e.code == 401
        except urllib.error.URLError as e:
            err = f"network error reaching {b}: {e.reason}"
            retry = True
        if not retry or idx == len(bases) - 1:
            sys.exit(err)

    br = resp.get("base_resp") or {}
    if br.get("status_code") not in (0, None):
        sys.exit(f"API error: {br}")
    out = resp["choices"][0]["message"].get("content") or ""
    if not a.raw:
        out = re.sub(r"<think>.*?</think>", "", out, flags=re.S).strip()
    u = resp.get("usage", {})
    print(out)
    print(f"[{a.model} {dt:.1f}s in={u.get('prompt_tokens')} out={u.get('completion_tokens')}]",
          file=sys.stderr)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    main()
