# minimax-toolkit

[English](README.md)

零依赖的 [MiniMax](https://www.minimax.io) 模型命令行工具(默认 MiniMax-M3),外加一个核心玩法:**让 Claude Code 以无头模式跑在 MiniMax 的 Anthropic 兼容端点上**——智能体任务完全不消耗 Claude 订阅额度。

来自一个真实工作流:Claude(订阅额度有限)把简单、批量的活——翻译、摘要、样板代码、JSON 提取、看图、多步文件杂务——委托给 MiniMax-M3(便宜,Coding Plan 下近乎无限量),自己的 token 只花在真正重要的决策上。

## 内容

| 文件 | 用途 |
|---|---|
| `minimax.py` | 一次性问答 CLI:文本、附带文件、图片(多模态)、system 提示词、stdin 管道。Python 3.8+,纯标准库。 |
| `mm-agent.ps1` / `mm-agent.sh` | 启动由 MiniMax 驱动的无头 Claude Code 会话——完整的工具调用智能体循环(读文件、跑白名单工具、改代码),按 MiniMax 价格计费。 |
| `mm_test.py` | 能力探针:指令遵循、逻辑陷阱、代码生成(本地实际执行并断言)、JSON 提取、翻译、精确字数约束、函数调用、视觉。 |

## 快速开始

```bash
export MINIMAX_API_KEY="your-key"     # 脚本只从环境变量读 key

python minimax.py "用一段话解释 CRDT"
python minimax.py -i screenshot.png "这张截图里报了什么错?"
python minimax.py -f app.py "审查这个文件里的 bug"
cat error.log | python minimax.py --stdin "根因是什么?"
```

回答走 stdout,耗时和 token 用量走 stderr,方便干净地接管道。

## 用 Claude Code 当智能体执行器

[Claude Code](https://claude.com/claude-code) 支持通过环境变量切换任意 Anthropic 兼容后端,而 MiniMax 恰好提供这样的端点——于是可以让完整的工具型智能体跑在 MiniMax-M3 上:

```bash
./mm-agent.sh "总结这个项目是做什么的" ~/code/myproject
./mm-agent.sh "修复 README.md 里的错别字" ~/code/myproject --permission-mode acceptEdits
```

```powershell
.\mm-agent.ps1 "修复 README.md 里的错别字" -Dir C:\code\myproject -AcceptEdits
```

原理就是设置:

```
ANTHROPIC_BASE_URL  = https://api.minimaxi.com/anthropic   (国际版用对应端点)
ANTHROPIC_AUTH_TOKEN = $MINIMAX_API_KEY
```

然后调用 `claude -p "<任务>" --model MiniMax-M3 --strict-mcp-config`。

## 端点:国内 vs 国际

key 与平台绑定——一个平台签发的 key 在另一个平台一律 401。

| 平台 | OpenAI 兼容 | Anthropic 兼容 |
|---|---|---|
| 国内 `platform.minimaxi.com`(Coding Plan key,`sk-cp…` 前缀) | `https://api.minimaxi.com/v1` | `https://api.minimaxi.com/anthropic` |
| 国际 `platform.minimax.io` | `https://api.minimax.io/v1` | `https://api.minimax.io/anthropic` |

默认指向国内平台。可用 `MINIMAX_BASE_URL`(`minimax.py` / `mm_test.py`)和 `MINIMAX_ANTHROPIC_BASE_URL`(`mm-agent`)覆盖。遇到 401 时 `minimax.py` 会自动改试另一个平台一次,并在 stderr 提示哪个能用。

## 能力探针

```bash
python mm_test.py            # 纯文本测试
python mm_test.py photo.png  # 附带视觉测试
```

截至 2026 年 6 月,MiniMax-M3 通过 8/8——包括生成代码被本地实际执行并通过全部用例、满足"恰好 7 个汉字"的苛刻约束、输出规范的工具调用、从图片里读出形状和文字——速度约 30–54 token/s(首次调用偶有约 50 秒冷启动)。

## 安全须知

- API key 只从环境变量 `MINIMAX_API_KEY` 读取;不落盘,仓库里永远不该出现 key。
- `mm-agent` 会让模型访问指定目录。先从只读任务开始;`-AcceptEdits` / `--permission-mode acceptEdits` 要有意识地授予,涉及写操作时优先用临时目录或 git worktree。
- `mm_test.py` 的代码生成测试会实际执行模型返回的代码(进程内命名空间里的纯算法片段)。介意的话先读一遍测试代码。
- 你发送的一切都会到达 MiniMax 服务器;不要把不便共享的内容喂进去。

## 许可证

[MIT](LICENSE)
