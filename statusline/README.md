# Claude Code 自定义状态栏

极简状态栏：框内只有 1 行，所有信息横向铺开；模型 / 思考开关 / effort / advisor / 当前目录收进顶边框（Catppuccin Mocha 配色）。

```
╭ 🤖 Sonnet 4.6 🧠  effort:max · advisor:Opus 4.7 · ~/Documents/AI_Root/Temp/claude ────────────────────────────────────╮
│ Context ↑184.8k ↓425 ⚡184.5k  $8.29 |  +575/-145  |  5h ██░░░░ 34% ↻ 2h11m 7d ███░░░ 47% ↻ 10h51m  ⏱ 47:08·api 29:59 │
╰───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

- **顶边框**：模型名 + 思考开关（`thinking.enabled`，🧠 亮=开）+ effort（`effort.level`）· advisor · 当前目录（`workspace.current_dir`，家目录缩成 `~`）
- **内容行**（横向铺开，组间 2 空格）：
  - `Context ↑入 ↓出 ⚡缓存` — 上下文用原始 token 数表示（`total_input/output_tokens` + `cache_read_input_tokens`）
  - `$花费 +增/-删`（`total_cost_usd` + `total_lines_added/removed`）
  - `5h bar % ↻重置  7d bar % ↻重置`（`rate_limits`，单空格相邻）
  - `⏱ 墙钟·api API耗时`（`total_duration_ms` + `total_api_duration_ms`）

条件字段缺失时自动隐藏（无订阅→5h/7d 不显示；未开思考→无 🧠）。整体宽度随内容自适应（示例约 121 格），窄终端可隐藏 advisor、缩短目录（`short_path` 的 `maxw`），或去掉部分分组。

> **字符宽度提示**：本脚本的 `FORCE_WIDE = {0x00D7}` 只把 `×` 当 2 格；`·`、箭头 `↑↓↻`、方块都按 1 格（与多数终端一致）。若某行右边框错位，多半是某个「东亚歧义宽度」字符在你终端按 2 格渲染——把它的码位加进 `FORCE_WIDE` 即可。

## 依赖

- **Claude Code ≥ 2.1.x**（statusLine stdin JSON 需含 `context_window` / `rate_limits` / `effort` 字段）
- **python3**（macOS 自带；Linux 一般自带）
- **5h / 7d 两行**需要 Claude.ai 的 Pro/Max 订阅，且在本次会话**首次 API 响应后**才会出现；无订阅时这两行自动隐藏。

## 安装

**一键安装（无需克隆）：**

```bash
curl -fsSL https://raw.githubusercontent.com/tita-agent/claude-code-toolbox/main/statusline/install.sh | bash
```

**或克隆后本地安装：**

```bash
git clone https://github.com/tita-agent/claude-code-toolbox
bash claude-code-toolbox/statusline/install.sh
```

安装脚本会：
1. 把 `statusline.py` 装到 `~/.claude/statusline.py`（本地有副本就复制，否则从仓库下载）；
2. 把 `statusLine` 配置**合并**进 `~/.claude/settings.json`（保留你已有的其它设置，并先备份成 `settings.json.bak`）；
3. 用样例数据渲染一次预览。

装完重启 Claude Code 或发送下一条消息即可生效。
（若使用了自定义配置目录，脚本会读取环境变量 `CLAUDE_CONFIG_DIR`。）

## 自定义

编辑 `~/.claude/statusline.py` 顶部的配置区：

| 变量 | 说明 |
|---|---|
| `PROMINENCE` | 显示程度开关：`"full"`=彩色边框；`"dim"`=低存在感双行（无边框/进度条/emoji，暗调单色，贴近原生状态栏，适配窄终端） |
| `ADVISOR` | 静态标签（Claude Code 无此数据源），设为 `""` 可隐藏 |
| `PLAN` | 静态标签（默认不显示，目录已取代它） |
| `ICON` / `ICON_W` | 模型名前的图标及其显示宽度 |
| `BAR_WIDTH` | 进度条宽度（格） |
| `C = {...}` | 各元素的 RGB 配色（`dim` 项即暗调单行的字色） |

5h/7d 进度条颜色按用量自动变化：<60% 绿、<85% 黄、≥85% 红。

**显示程度开关**：把 `PROMINENCE` 改成 `"dim"` 即切换为低存在感**双行**（无边框/进度条/emoji，暗调单色，自动适配窄终端；思考开启时显示 `think`），例如：

```
ctx ↑184.8k ↓425 cached 184.5k  |  5h[34% (↻2h11m)] · 7d[47% (↻10h51m)]
Sonnet 4.6 · max · think  |  $8.29 +575/-145 · 47:08 api 29:59 ·  …/my-project
```

## 字符宽度对齐问题

不同终端对「东亚歧义宽度」字符的渲染宽度不同。若某一行右边框对不齐：

- `Max×5` 的 `×`(U+00D7) 已通过脚本里的 `FORCE_WIDE = {0x00D7}` 强制按 2 格计算（适配简体中文环境的终端）。
- 若新机器的终端把 `×` 渲染成 1 格、导致 `plan` 行反而多出一格，把该行改成 `FORCE_WIDE = set()` 即可。
- 其它字符（如进度条方块、`↻`）若出现错位，把对应字符的 Unicode 码位加进 `FORCE_WIDE`。

## 卸载

删除脚本，并从 `~/.claude/settings.json` 中移除 `"statusLine"` 键（或还原 `settings.json.bak`）：

```bash
rm ~/.claude/statusline.py
python3 - <<'PY'
import json, os
p = os.path.expanduser("~/.claude/settings.json")
d = json.load(open(p, encoding="utf-8"))
d.pop("statusLine", None)
json.dump(d, open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
PY
```
