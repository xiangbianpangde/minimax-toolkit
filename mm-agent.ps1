# mm-agent.ps1 - run a headless Claude Code agent backed by MiniMax (Anthropic-compatible endpoint).
# Requires: Claude Code CLI (`claude`) installed, MINIMAX_API_KEY env var.
# International platform: set MINIMAX_ANTHROPIC_BASE_URL=https://api.minimax.io/anthropic
#
# Usage:
#   .\mm-agent.ps1 "summarize what this project does"
#   .\mm-agent.ps1 "fix the typos in README.md" -Dir C:\path\to\project -AcceptEdits
#   .\mm-agent.ps1 "run the tests and summarize" -AllowedTools "Bash(npm test:*)","Read"
param(
    [Parameter(Mandatory = $true, Position = 0)][string]$Prompt,
    [string]$Dir = (Get-Location).Path,
    [string]$Model = $(if ($env:MINIMAX_MODEL) { $env:MINIMAX_MODEL } else { "MiniMax-M3" }),
    [string]$BaseUrl = $(if ($env:MINIMAX_ANTHROPIC_BASE_URL) { $env:MINIMAX_ANTHROPIC_BASE_URL } else { "https://api.minimaxi.com/anthropic" }),
    [int]$MaxTurns = 30,
    [string[]]$AllowedTools,
    [switch]$AcceptEdits
)

if (-not $env:MINIMAX_API_KEY) { Write-Error "MINIMAX_API_KEY not set"; exit 1 }

$env:ANTHROPIC_BASE_URL = $BaseUrl
$env:ANTHROPIC_AUTH_TOKEN = $env:MINIMAX_API_KEY
$env:ANTHROPIC_API_KEY = ""

$extra = @()
if ($AcceptEdits) { $extra += @("--permission-mode", "acceptEdits") }
if ($AllowedTools) { $extra += @("--allowedTools", ($AllowedTools -join ",")) }

Set-Location $Dir
claude -p $Prompt --model $Model --strict-mcp-config --max-turns $MaxTurns @extra
