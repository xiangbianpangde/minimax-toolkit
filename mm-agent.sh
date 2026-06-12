#!/usr/bin/env bash
# mm-agent.sh - run a headless Claude Code agent backed by MiniMax (Anthropic-compatible endpoint).
# Requires: Claude Code CLI (`claude`) installed, MINIMAX_API_KEY env var.
# International platform: export MINIMAX_ANTHROPIC_BASE_URL=https://api.minimax.io/anthropic
#
# Usage:
#   ./mm-agent.sh "task prompt" [workdir] [extra claude flags...]
#   ./mm-agent.sh "summarize what this project does" ~/code/proj
#   ./mm-agent.sh "fix the typos in README.md" ~/code/proj --permission-mode acceptEdits
set -euo pipefail

PROMPT="${1:?usage: mm-agent.sh \"task prompt\" [workdir] [extra claude flags...]}"
shift
if [ "$#" -gt 0 ] && [ -d "$1" ]; then
  cd "$1"
  shift
fi

export ANTHROPIC_BASE_URL="${MINIMAX_ANTHROPIC_BASE_URL:-https://api.minimaxi.com/anthropic}"
export ANTHROPIC_AUTH_TOKEN="${MINIMAX_API_KEY:?MINIMAX_API_KEY not set}"
export ANTHROPIC_API_KEY=""

exec claude -p "$PROMPT" --model "${MINIMAX_MODEL:-MiniMax-M3}" --strict-mcp-config --max-turns "${MAX_TURNS:-30}" "$@"
