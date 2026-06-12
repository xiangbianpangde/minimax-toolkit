# minimax-toolkit

[中文文档](README.zh-CN.md)

Zero-dependency helpers for using [MiniMax](https://www.minimax.io) models (MiniMax-M3 by default) from the command line — and for running **Claude Code as a headless agent on MiniMax's Anthropic-compatible endpoint**, so agentic tasks don't consume your Claude subscription quota.

Born from a real workflow: Claude (limited subscription quota) delegates simple or bulk work — translation, summarization, boilerplate, JSON extraction, image description, multi-step file chores — to MiniMax-M3 (cheap, or effectively unlimited on a Coding Plan), and only spends its own tokens on the decisions that matter.

## What's inside

| File | What it does |
|---|---|
| `minimax.py` | One-shot query CLI: text, attached files, images (multimodal), system prompt, stdin piping. Python 3.8+, stdlib only. |
| `mm-agent.ps1` / `mm-agent.sh` | Launch a headless Claude Code session backed by MiniMax — a full tool-using agent loop (read files, run allowed tools, edit) at MiniMax prices. |
| `mm_test.py` | Capability probe: instruction following, logic traps, code generation (executed and asserted locally), JSON extraction, translation, strict length constraints, function calling, vision. |

## Quick start

```bash
export MINIMAX_API_KEY="your-key"     # the scripts only ever read the key from the env

python minimax.py "Explain CRDTs in one paragraph"
python minimax.py -i screenshot.png "What error does this screenshot show?"
python minimax.py -f app.py "Review this file for bugs"
cat error.log | python minimax.py --stdin "What is the root cause?"
```

The answer goes to stdout, timing and token usage go to stderr, so output pipes cleanly.

## Claude Code as the agent harness

[Claude Code](https://claude.com/claude-code) accepts any Anthropic-compatible backend via environment variables, and MiniMax provides one — so you can run a full tool-using agent on MiniMax-M3:

```bash
./mm-agent.sh "summarize what this project does" ~/code/myproject
./mm-agent.sh "fix the typos in README.md" ~/code/myproject --permission-mode acceptEdits
```

```powershell
.\mm-agent.ps1 "fix the typos in README.md" -Dir C:\code\myproject -AcceptEdits
```

Under the hood it just sets

```
ANTHROPIC_BASE_URL  = https://api.minimaxi.com/anthropic   (or the international endpoint)
ANTHROPIC_AUTH_TOKEN = $MINIMAX_API_KEY
```

and calls `claude -p "<task>" --model MiniMax-M3 --strict-mcp-config`.

## Endpoints: China vs international

Keys are platform-bound — a key issued by one platform returns 401 on the other.

| Platform | OpenAI-compatible | Anthropic-compatible |
|---|---|---|
| China — `platform.minimaxi.com` (Coding Plan keys, `sk-cp…` prefix) | `https://api.minimaxi.com/v1` | `https://api.minimaxi.com/anthropic` |
| International — `platform.minimax.io` | `https://api.minimax.io/v1` | `https://api.minimax.io/anthropic` |

Defaults point at the China platform. Override with `MINIMAX_BASE_URL` (for `minimax.py` / `mm_test.py`) and `MINIMAX_ANTHROPIC_BASE_URL` (for `mm-agent`). On a 401, `minimax.py` automatically retries the sibling platform once and tells you on stderr which one worked.

## Capability probe

```bash
python mm_test.py            # text-only tests
python mm_test.py photo.png  # also exercise vision
```

As of June 2026, MiniMax-M3 passed 8/8 — including executing its generated code against local test cases, satisfying an exact-character-count constraint, emitting well-formed tool calls, and reading shapes/text out of images — at roughly 30–54 tokens/s (occasional ~50 s cold start on the first call).

## Security notes

- API keys are read from the `MINIMAX_API_KEY` environment variable only; nothing is written to disk and no key ever belongs in this repo.
- `mm-agent` gives the model access to the chosen directory. Start with read-only tasks; grant `-AcceptEdits` / `--permission-mode acceptEdits` deliberately, and prefer a scratch directory or git worktree for anything that writes.
- `mm_test.py` executes the code the model returns for its code-generation test (plain algorithmic snippets in an in-process namespace). Read the test before running it if that bothers you.
- Everything you send goes to MiniMax's servers; don't pipe in content you aren't comfortable sharing with them.

## License

[MIT](LICENSE)
