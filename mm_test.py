"""Capability probe for MiniMax models via the OpenAI-compatible endpoint.

Usage:  python mm_test.py [image.png]
        (pass any image to also exercise the vision test)

Env:    MINIMAX_API_KEY   required
        MINIMAX_BASE_URL  default https://api.minimaxi.com/v1
                          (international: https://api.minimax.io/v1)
        MINIMAX_MODEL     default MiniMax-M3

Tests: instruction following, logic traps, code generation (executed and
asserted locally), JSON extraction (Chinese source text), EN->ZH translation,
exact-length constraint, function calling, vision. Mixed-language on purpose.
"""
import base64
import json
import os
import re
import sys
import time
import urllib.request
import urllib.error

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

KEY = os.environ["MINIMAX_API_KEY"]
BASE = os.environ.get("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1")
MODEL = os.environ.get("MINIMAX_MODEL", "MiniMax-M3")


def call(messages, max_tokens=8192, **kw):
    body = {"model": MODEL, "messages": messages, "max_tokens": max_tokens}
    body.update(kw)
    req = urllib.request.Request(
        BASE + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:500]}")
    dt = time.time() - t0
    br = data.get("base_resp") or {}
    if br.get("status_code") not in (0, None):
        raise RuntimeError(f"base_resp error: {br}")
    msg = data["choices"][0]["message"]
    content = msg.get("content") or ""
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()
    if not content and msg.get("reasoning_content"):
        content = "[empty content; reasoning_content present: %s]" % msg["reasoning_content"][:200]
    return content, msg, dt, data.get("usage", {})


def show(name, content, dt, usage, limit=700):
    out = usage.get("completion_tokens") or 0
    tps = out / dt if dt else 0
    print(f"\n===== {name} [{dt:.1f}s | in={usage.get('prompt_tokens')} out={out} | {tps:.0f} t/s]")
    print(content[:limit] + ("…[truncated]" if len(content) > limit else ""))


def run(name, fn):
    try:
        fn()
    except Exception as e:
        print(f"\n===== {name} FAILED: {e}")


def t1_ping():
    c, _, dt, u = call([{"role": "user", "content": "Reply with exactly: OK"}])
    show("1.ping/instruction", c, dt, u)


def t2_logic():
    q = ("Two questions, answer each with just a number on its own line:\n"
         "a) A bat and a ball cost $1.10 total. The bat costs $1.00 more than the ball. "
         "How much does the ball cost (in dollars)?\n"
         "b) What is the remainder when 2^100 is divided by 7?")
    c, _, dt, u = call([{"role": "user", "content": q}])
    show("2.logic (expect 0.05 / 2)", c, dt, u)


def t3_code():
    q = ("Write a Python function merge_intervals(intervals) that merges overlapping "
         "intervals and returns them sorted. Return ONLY a python code block, no explanation.")
    c, _, dt, u = call([{"role": "user", "content": q}])
    m = re.search(r"```(?:python)?\s*(.*?)```", c, re.S)
    code = m.group(1) if m else c
    verdict = "PASS"
    try:
        ns = {}
        exec(code, ns)  # executes model-generated code; review before reusing elsewhere
        f = ns["merge_intervals"]
        norm = lambda r: [list(x) for x in r]
        assert norm(f([[1, 3], [2, 6], [8, 10], [15, 18]])) == [[1, 6], [8, 10], [15, 18]]
        assert norm(f([[1, 4], [4, 5]])) == [[1, 5]]
        assert norm(f([])) == []
        assert norm(f([[5, 6], [1, 2]])) == [[1, 2], [5, 6]]
    except Exception as e:
        verdict = f"FAIL ({e})"
    show(f"3.code exec-> {verdict}", c, dt, u, limit=400)


def t4_json():
    q = ('从下面文本提取信息,只输出 JSON,不要任何其他文字。格式: '
         '{"name": str, "date": "YYYY-MM-DD", "amount": float, "items": [str]}\n'
         '文本: 2026年6月3日,张伟在京东买了机械键盘和鼠标垫,共花费458.5元')
    c, _, dt, u = call([{"role": "user", "content": q}])
    raw = re.sub(r"```(?:json)?|```", "", c).strip()
    try:
        obj = json.loads(raw)
        ok = set(obj) >= {"name", "date", "amount", "items"}
        verdict = f"valid JSON, keys ok={ok}: {obj}"
    except Exception as e:
        verdict = f"INVALID JSON ({e})"
    show("4.json", verdict, dt, u)


def t5_zh():
    q = ("把这句话翻译成地道的中文,只输出译文: The proposed amendment, while "
         "well-intentioned, would inadvertently penalize the very communities "
         "it purports to protect.")
    c, _, dt, u = call([{"role": "user", "content": q}])
    show("5.en->zh translation", c, dt, u)


def t6_constraint():
    c, _, dt, u = call([{"role": "user", "content": "用恰好7个汉字回答:天空为什么是蓝色的?不要标点。"}])
    n = len(re.sub(r"[^一-鿿]", "", c))
    show(f"6.exact-7-hanzi (got {n})", c, dt, u)


def t7_tools():
    tools = [{
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather for a city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string"},
                    "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
                },
                "required": ["city"],
            },
        },
    }]
    c, msg, dt, u = call(
        [{"role": "user", "content": "What's the temperature in Tokyo right now, in celsius?"}],
        tools=tools)
    tc = msg.get("tool_calls")
    if tc:
        res = "; ".join(f"{t['function']['name']}({t['function']['arguments']})" for t in tc)
        show("7.tool-calling -> CALLED", res, dt, u)
    else:
        show("7.tool-calling -> NO tool_calls, content:", c, dt, u)


def t8_vision(path):
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    msgs = [{"role": "user", "content": [
        {"type": "text", "text": "Describe this image in one or two sentences: "
                                 "what shapes, colors, text or numbers do you see?"},
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
    ]}]
    c, _, dt, u = call(msgs)
    show("8.vision", c, dt, u)


if __name__ == "__main__":
    print(f"endpoint={BASE} model={MODEL}")
    run("1", t1_ping)
    run("2", t2_logic)
    run("3", t3_code)
    run("4", t4_json)
    run("5", t5_zh)
    run("6", t6_constraint)
    run("7", t7_tools)
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        run("8", lambda: t8_vision(sys.argv[1]))
    else:
        print("\n(no image passed - skipping vision test; usage: python mm_test.py image.png)")
    print("\ndone")
