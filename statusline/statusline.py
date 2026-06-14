#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Claude Code custom statusline — boxed, multi-line, Catppuccin-Mocha palette.

Renders (single content row; meta lives in the top border):
  ╭ 🤖 Sonnet 4.6 🧠  effort:max · advisor:Opus 4.7 · ~/…/claude ───────────────────────────╮
  │ 上下文 ↑184.8k ↓425 ⚡184.5k  $8.29 +575/-145  5h ██░░░░ 34% ↻2h11m 7d ███░░░ 47% ↻10h51m  ⏱ 47:08·api 29:59 │
  ╰──────────────────────────────────────────────────────────────────────────────────────────╯

With PROMINENCE = "dim" it collapses to one low-key monochrome line (no box/bars/emoji):
  Sonnet 4.6 · max  | ↑184.8k ↓425 cache 184.5k · $8.29 | +575/-145 |  5h 34% ↻2h11m · 7d 47% ↻10h51m · 47:08 api 29:59 ·  ~/…/claude

Data comes from the statusLine stdin JSON (Claude Code >= 2.1.x).
Run `python3 statusline.py --test` to preview with sample data.
"""
import sys, json, re, os, unicodedata, time

# ─────────────────────────── user-editable config ───────────────────────────
# These two have NO data source in Claude Code — they are static labels.
ADVISOR = "Opus 4.7"   # edit to taste, or set to "" to hide the advisor field
PLAN    = "Max 20"      # (no longer shown — current dir replaced it in the top border)
ICON    = "🤖"          # glyph before the model name; ICON_W is its display width
ICON_W  = 2
BAR_WIDTH = 6          # width of each tiled usage bar in cells
PROMINENCE = "full"    # "full" = colorful boxed (current) | "dim" = low-key monochrome one-liner
# ─────────────────────────────────────────────────────────────────────────────

# Catppuccin Mocha palette (R, G, B)
C = {
    "text":   (205, 214, 244),
    "subtext":(166, 173, 200),
    "label":  (108, 112, 134),  # dim gray-blue for "effort:" etc.
    "border": (88,  91,  112),
    "peach":  (250, 179, 135),  # effort value
    "sky":    (137, 220, 235),  # advisor value
    "mauve":  (203, 166, 247),  # plan value
    "teal":   (148, 226, 213),  # context
    "green":  (166, 227, 161),
    "yellow": (249, 226, 175),
    "red":    (243, 139, 168),
    "dim":    (127, 132, 156),
    "faint":  (70, 74, 90),   # dim-mode one-liner text — lowest presence, tune here
}
RESET = "\033[0m"

def fg(rgb):
    return "\033[38;2;%d;%d;%dm" % rgb

def dim_rgb(rgb, f=0.32):
    return tuple(max(0, int(c * f)) for c in rgb)

def paint(s, key_or_rgb):
    rgb = C[key_or_rgb] if isinstance(key_or_rgb, str) else key_or_rgb
    return fg(rgb) + s + RESET

ANSI_RE = re.compile(r"\033\[[0-9;]*m")

# East-Asian 'Ambiguous' glyphs that THIS terminal renders 2-wide (CJK locale).
# Block elements / arrows used for bars render 1-wide, so they stay out of this set.
FORCE_WIDE = {0x00D7}  # × renders 2-wide here; · (U+00B7) renders 1-wide, so NOT listed

def vwidth(s):
    """Visible terminal width: ANSI=0, combining/ZWJ/VS=0, CJK/emoji W&F=2, else 1.
    Block-element & arrow glyphs (East-Asian 'Ambiguous') counted as 1, matching
    modern non-CJK-wide terminals (as seen in the reference screenshot)."""
    s = ANSI_RE.sub("", s)
    w = 0
    for ch in s:
        o = ord(ch)
        cat = unicodedata.category(ch)
        if cat in ("Mn", "Me", "Cf") or o in (0x200D,) or 0xFE00 <= o <= 0xFE0F:
            continue
        if o >= 0x1F000 or o in FORCE_WIDE:  # SMP emoji or forced-wide ambiguous
            w += 2
            continue
        eaw = unicodedata.east_asian_width(ch)
        w += 2 if eaw in ("W", "F") else 1
    return w

def bar(pct, color, width=None):
    w = width or BAR_WIDTH
    pct = max(0.0, min(100.0, pct))
    filled = min(w, max(0, int(round(pct / 100.0 * w))))
    rgb = C[color] if isinstance(color, str) else color
    on  = fg(rgb) + "█" * filled
    off = fg(dim_rgb(rgb)) + "░" * (w - filled)
    return on + off + RESET

def usage_color(pct):
    if pct >= 85: return "red"
    if pct >= 60: return "yellow"
    return "green"

def fmt_elapsed(ms):
    s = int(ms // 1000)
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h: return "%d:%02d:%02d" % (h, m, sec)
    return "%02d:%02d" % (m, sec)

def fmt_reset(resets_at, now):
    if not resets_at:
        return ""
    secs = int(resets_at - now)
    if secs <= 0:
        return "now"
    d, rem = divmod(secs, 86400)
    h, rem = divmod(rem, 3600)
    m, _   = divmod(rem, 60)
    if d:  return "%dd %dh" % (d, h)
    if h:  return "%dh %dm" % (h, m)
    return "%dm" % m

def kfmt(n):
    """Compact integer: 1234 -> 1.2k, 1000000 -> 1.0M."""
    n = int(n or 0)
    if n >= 1_000_000: return "%.1fM" % (n / 1e6)
    if n >= 1_000:     return "%.1fk" % (n / 1e3)
    return str(n)

def short_path(p, maxw=46):
    """Collapse $HOME to ~ and, if still too wide, keep only the last 2 parts."""
    try:
        home = os.path.expanduser("~")
    except Exception:
        home = ""
    if home and p.startswith(home):
        p = "~" + p[len(home):]
    if vwidth(p) <= maxw:
        return p
    parts = [x for x in p.split("/") if x]
    tail = parts[-2:] if len(parts) >= 2 else parts
    return "…/" + "/".join(tail)

def pad_to(s, target):
    """Right-pad string with spaces until its visible width == target."""
    gap = target - vwidth(s)
    return s + " " * max(0, gap)

def metric_row(label, label_w, pct, color, pct_color, trailer):
    lbl = paint(pad_to(label, label_w), "label")
    pct_txt = paint("%5.1f%%" % pct, pct_color)
    return "%s %s  %s  %s" % (lbl, bar(pct, color), pct_txt, trailer)

def build(data):
    now = time.time()
    model = (data.get("model") or {}).get("display_name") or "Claude"
    effort = ((data.get("effort") or {}).get("level")) or ""
    thinking = bool((data.get("thinking") or {}).get("enabled"))

    cost = data.get("cost") or {}
    elapsed     = fmt_elapsed(cost.get("total_duration_ms") or 0)
    api_elapsed = fmt_elapsed(cost.get("total_api_duration_ms") or 0)
    usd     = cost.get("total_cost_usd") or 0.0
    added   = cost.get("total_lines_added") or 0
    removed = cost.get("total_lines_removed") or 0

    # context window: percentage, total capacity, raw tokens, cache hits
    cw = data.get("context_window") or {}
    cu = cw.get("current_usage") or {}
    size      = cw.get("context_window_size") or 0
    cache_tok = cu.get("cache_read_input_tokens") or 0
    ctx_pct   = cw.get("used_percentage")
    in_tok    = cw.get("total_input_tokens")
    out_tok   = cw.get("total_output_tokens")
    if in_tok is None:
        in_tok = (cu.get("input_tokens", 0) + cu.get("cache_creation_input_tokens", 0)
                  + cu.get("cache_read_input_tokens", 0))
    if out_tok is None:
        out_tok = cu.get("output_tokens", 0)
    if ctx_pct is None:
        ctx_pct = (in_tok / size * 100.0) if size else 0.0

    rl = data.get("rate_limits") or {}
    fh = rl.get("five_hour") or {}
    sd = rl.get("seven_day") or {}

    ws  = data.get("workspace") or {}
    cwd = ws.get("current_dir") or data.get("cwd") or ""

    # ── low-presence mode: dim monochrome, 2 lines (fits narrow terminals) ──
    # line 1: tokens  |  5h · 7d           (must-see live usage, kept short)
    # line 2: model · effort  |  $cost +/-lines · dur ·  dir
    if PROMINENCE == "dim":
        def line(pairs):
            items = []
            for text, sep in pairs:
                if text:
                    items.append(sep + text if items else text)
            return "".join(items)

        l1 = [("ctx ↑%s ↓%s cached %s" % (kfmt(in_tok), kfmt(out_tok), kfmt(cache_tok)), "")]
        for label, win, sep in (("5h", fh, " | "), ("7d", sd, " · ")):
            if not win:
                continue
            p = float(win.get("used_percentage") or 0)
            rs = fmt_reset(win.get("resets_at"), now).replace(" ", "")
            l1.append(("%s[%.0f%% (↻%s)]" % (label, p, rs), sep))

        model_short = re.sub(r"\s*\([^)]*\)", "", model)  # drop "(1M context)" etc.
        l2 = [
            (model_short, ""), 
            ("think" if thinking else "", "·"),   # thinking on/off (shown only when on)
            (effort, "·"),
            ("$%.2f" % usd, " | "),
            ("+%d/-%d" % (added, removed), " "),
            ("%s api %s" % (elapsed, api_elapsed), " · "),
            (short_path(cwd, 24) if cwd else "", " ·  "),
        ]
        f = fg(C["faint"])
        return f + line(l1) + RESET + "\n" + f + line(l2) + RESET

    dot = paint("·", "dim")

    # ── single content row: context tokens · cost · 5h/7d · durations ──
    # context is represented by its raw token counts (no bar/percentage)
    ctx = (paint("Context", "label") + " "
           + paint("↑" + kfmt(in_tok), "sky") + " "
           + paint("↓" + kfmt(out_tok), "mauve") + " "
           + paint("⚡", "yellow") + paint(kfmt(cache_tok), "subtext"))

    cost_seg = (paint("$%.2f" % usd, "green") + " |  "
                + paint("+%d" % added, "green") + paint("/", "dim")
                + paint("-%d" % removed, "red"))

    windows = []
    for label, win in (("|  5h", fh), ("7d", sd)):
        if not win:
            continue
        p = float(win.get("used_percentage") or 0)
        col = usage_color(p)
        rs = fmt_reset(win.get("resets_at"), now).replace(" ", "")
        windows.append(paint(label, "label") + " " + bar(p, col)
                       + " " + paint("%.0f%%" % p, col)
                       + " " + paint("↻ ", "dim") + paint(rs, "subtext"))
    usage_seg = " ".join(windows)   # 5h and 7d share a single space

    dur_seg = (paint("⏱ ", "dim") + paint(elapsed, "subtext")
               + dot + paint("api ", "label") + paint(api_elapsed, "subtext"))

    groups = [ctx, cost_seg] + ([usage_seg] if usage_seg else []) + [dur_seg]
    rows = ["  ".join(groups)]

    # ── top border carries model + thinking + effort / advisor / current dir ──
    meta = []
    if effort:  meta.append(paint("effort:", "label") + paint(effort, "peach"))
    if ADVISOR: meta.append(paint("advisor:", "label") + paint(ADVISOR, "sky"))
    if cwd:     meta.append(paint(short_path(cwd), "subtext"))
    think = (" " + paint("🧠", "mauve")) if thinking else ""
    title = ICON + " " + paint(model, "text") + think
    if meta:
        title += "  " + paint(" · ", "dim").join(meta)

    # ── box geometry ──  (each content row renders as "│ " + inner + " │")
    inner = max(max(vwidth(r) for r in rows), vwidth(title) + 2)
    b = lambda s: paint(s, "border")
    left = b("╭ ") + title + " "
    dashes = max(2, (inner + 4) - vwidth(left) - 1)   # 1 cell for the "╮" corner
    top = left + b("─" * dashes) + b("╮")
    bottom = b("╰" + "─" * (inner + 2) + "╯")

    out = [top]
    for r in rows:
        out.append(b("│ ") + pad_to(r, inner) + b(" │"))
    out.append(bottom)
    return "\n".join(out)

SAMPLE = {
    "model": {"display_name": "Sonnet 4.6"},
    "effort": {"level": "max"},
    "thinking": {"enabled": True},
    "workspace": {"current_dir": os.path.expanduser("~/code/my-project")},
    "cost": {
        "total_duration_ms": 2828000, "total_api_duration_ms": 1799000,
        "total_cost_usd": 8.29, "total_lines_added": 575, "total_lines_removed": 145,
    },
    "context_window": {
        "used_percentage": 18.5, "context_window_size": 1000000,
        "total_input_tokens": 184800, "total_output_tokens": 425,
        "current_usage": {"cache_read_input_tokens": 184500},
    },
    "rate_limits": {
        "five_hour": {"used_percentage": 34.0, "resets_at": time.time() + (2 * 3600 + 11 * 60)},
        "seven_day": {"used_percentage": 47.0, "resets_at": time.time() + (10 * 3600 + 51 * 60)},
    },
}

def main():
    if "--test" in sys.argv:
        data = SAMPLE
    else:
        try:
            data = json.load(sys.stdin)
        except Exception:
            data = {}
    out = build(data)
    if "--test" in sys.argv:
        # alignment check: print stripped lines + visible widths
        for ln in out.split("\n"):
            print("%3d | %s" % (vwidth(ln), ANSI_RE.sub("", ln)))
        print()
    sys.stdout.write(out)

if __name__ == "__main__":
    main()
