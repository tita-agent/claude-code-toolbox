# claude-code-toolbox

收集各种 [Claude Code](https://claude.com/claude-code) 的小工具、插件与配置。每个工具放在自己的子目录里，自带 `README.md` 和一键安装脚本。

## 工具列表

| 工具 | 说明 | 一键安装 |
|---|---|---|
| [**statusline**](statusline/) | 自定义状态栏：模型 / effort / 思考开关 / 上下文 token / 5h·7d 用量窗口 / 花费·增删 / 耗时 / 当前目录。支持彩色边框（`full`）与低存在感单色（`dim`）两种风格。 | `curl -fsSL https://raw.githubusercontent.com/tita-agent/claude-code-toolbox/main/statusline/install.sh \| bash` |

### statusline 预览

彩色边框模式（`PROMINENCE = "full"`）：

```
╭ 🤖 Sonnet 4.6 🧠  effort:max · advisor:Opus 4.7 · ~/code/my-project ─────────────────────╮
│ 上下文 ↑184.8k ↓425 ⚡184.5k  $8.29 +575/-145  5h ██░░░░ 34% ↻2h11m 7d ███░░░ 47% ↻10h51m  ⏱ 47:08·api 29:59 │
╰──────────────────────────────────────────────────────────────────────────────────────────╯
```

低存在感模式（`PROMINENCE = "dim"`）：

```
ctx ↑184.8k ↓425 cached 184.5k  |  5h[34% (↻2h11m)] · 7d[47% (↻10h51m)]
Sonnet 4.6 · max · think  |  $8.29 +575/-145 · 47:08 api 29:59 ·  …/my-project
```

## 增加新工具

1. 新建子目录 `<tool-name>/`，放入工具文件 + `README.md` + `install.sh`；
2. `install.sh` 建议支持「本地副本优先、否则从 raw URL 下载」，以便 `curl | bash` 远程一键安装；
3. 在上面的工具列表里加一行。

## 依赖

各工具的具体依赖见其子目录 README。通用前提：已安装 [Claude Code](https://claude.com/claude-code)（≥ 2.1.x）。

## License

[MIT](LICENSE)
