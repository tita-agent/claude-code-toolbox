#!/usr/bin/env bash
# 一键安装 Claude Code 自定义状态栏。
#
# 远程一键安装（无需克隆仓库）:
#   curl -fsSL https://raw.githubusercontent.com/tita-agent/claude-code-toolbox/main/statusline/install.sh | bash
#
# 或克隆后本地安装:
#   git clone https://github.com/tita-agent/claude-code-toolbox && bash claude-code-toolbox/statusline/install.sh
#
# 行为: 把 statusline.py 装到 ~/.claude/，并把 statusLine 配置「合并」进
#       ~/.claude/settings.json（保留你已有的其它设置，会先自动备份）。
set -euo pipefail

RAW_BASE="${RAW_BASE:-https://raw.githubusercontent.com/tita-agent/claude-code-toolbox/main/statusline}"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
DEST="$CLAUDE_DIR/statusline.py"
SETTINGS="$CLAUDE_DIR/settings.json"

# 脚本所在目录（管道执行 curl|bash 时取不到，留空即走下载分支）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-}")" 2>/dev/null && pwd || true)"

# 1) 依赖检查：状态栏脚本运行时需要 python3
if ! command -v python3 >/dev/null 2>&1; then
  echo "✗ 未找到 python3，状态栏脚本依赖它，请先安装 python3。" >&2
  exit 1
fi
mkdir -p "$CLAUDE_DIR"

# 2) 取得 statusline.py：优先用本地克隆副本，否则从仓库下载
if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/statusline.py" ]; then
  cp "$SCRIPT_DIR/statusline.py" "$DEST"
  echo "✓ 已从本地安装脚本: $DEST"
else
  echo "↓ 从仓库下载 statusline.py ..."
  curl -fsSL "$RAW_BASE/statusline.py" -o "$DEST"
  echo "✓ 已下载安装: $DEST"
fi
chmod +x "$DEST"

# 3) 把 statusLine 合并进 settings.json（保留其它键，自动备份）
python3 - "$SETTINGS" "$DEST" <<'PY'
import json, os, sys, shutil
settings_path, dest = sys.argv[1], sys.argv[2]
data = {}
if os.path.exists(settings_path):
    shutil.copy(settings_path, settings_path + ".bak")
    print("✓ 已备份原配置: %s.bak" % settings_path)
    try:
        with open(settings_path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print("! 原 settings.json 解析失败(%s)，将新建一个干净的配置。" % e)
        data = {}
data["statusLine"] = {
    "type": "command",
    "command": "python3 " + dest,
    "padding": 0,
    "refreshInterval": 10,
}
os.makedirs(os.path.dirname(settings_path), exist_ok=True)
with open(settings_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
    f.write("\n")
print("✓ 已写入 statusLine 配置: %s" % settings_path)
PY

# 4) 预览（用样例数据渲染一次）
echo
echo "── 预览 ─────────────────────────────────"
python3 - "$DEST" <<'PY' | python3 "$DEST"
import json, sys, time
sample = {
    "model": {"display_name": "Sonnet 4.6"}, "effort": {"level": "max"},
    "thinking": {"enabled": True}, "workspace": {"current_dir": "/home/me/code/my-project"},
    "cost": {"total_duration_ms": 132000, "total_api_duration_ms": 90000,
             "total_cost_usd": 0.42, "total_lines_added": 128, "total_lines_removed": 34},
    "context_window": {"used_percentage": 2.0, "context_window_size": 1000000,
                       "total_input_tokens": 20100, "total_output_tokens": 3600,
                       "current_usage": {"cache_read_input_tokens": 16300}},
    "rate_limits": {"five_hour": {"used_percentage": 24.0, "resets_at": time.time() + 1560},
                    "seven_day": {"used_percentage": 94.0, "resets_at": time.time() + 151200}},
}
print(json.dumps(sample))
PY
echo
echo
echo "─────────────────────────────────────────"
echo "✓ 完成！重启 Claude Code（或发送下一条消息）即可看到状态栏。"
echo "  自定义: 编辑 $DEST 顶部的 PROMINENCE / ADVISOR / ICON / 配色 等。"
