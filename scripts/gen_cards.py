#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitHub 主页数据卡生成器（零外部依赖，只用标准库）
用法：GITHUB_TOKEN=xxx GITHUB_LOGIN=yyy python gen_cards.py
输出：assets/stats.svg / langs.svg / streak.svg / activity.svg
"""

import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone

# Windows 控制台可能不是 UTF-8，强制改 stdout 编码
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

TOKEN = os.environ.get("GITHUB_TOKEN", "")
LOGIN = os.environ.get("GITHUB_LOGIN", "aini123152011")
OUT = os.environ.get("OUT_DIR", "assets")

BG = "#0d1117"
CARD_BG = "#0d1117"
BORDER = "#21262d"
CYAN = "#22d3ee"
PURPLE = "#818cf8"
PINK = "#f472b6"
TEXT = "#c9d1d9"
MUTED = "#64748b"
DIM = "#8b949e"
GREEN = "#34d399"

FONT = "'Segoe UI','PingFang SC','Microsoft YaHei',system-ui,sans-serif"
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,monospace"


# ─────────────────────────── GraphQL ───────────────────────────
def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "card-gen",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]


QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false,
                 orderBy: {field: STARGAZERS, direction: DESC}) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        diskUsage
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount }
        }
      }
    }
  }
}
"""


# ─────────────────────────── 工具 ───────────────────────────
def esc(s):
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def svg_open(w, h, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">\n'
        f'  <defs>\n'
        f'    <style>\n'
        f'      .t  {{ font-family: {FONT}; fill: {TEXT}; }}\n'
        f'      .m  {{ font-family: {MONO}; fill: {TEXT}; }}\n'
        f'      .lb {{ font-size: 11px; fill: {MUTED}; letter-spacing: 0.6px; }}\n'
        f'      .vl {{ font-size: 14px; font-weight: 600; fill: {TEXT}; }}\n'
        f'      .hd {{ font-size: 13px; font-weight: 700; fill: {CYAN}; letter-spacing: 1.2px; }}\n'
        f'    </style>\n'
        f'    <linearGradient id="ac" x1="0" y1="0" x2="1" y2="0">\n'
        f'      <stop offset="0%" stop-color="{CYAN}"/>\n'
        f'      <stop offset="55%" stop-color="{PURPLE}"/>\n'
        f'      <stop offset="100%" stop-color="{PINK}"/>\n'
        f'    </linearGradient>\n'
        f'    <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">\n'
        f'      <stop offset="0%" stop-color="{PURPLE}" stop-opacity="0.45"/>\n'
        f'      <stop offset="100%" stop-color="{PURPLE}" stop-opacity="0.02"/>\n'
        f'    </linearGradient>\n'
        f'  </defs>\n'
        f'  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" '
        f'fill="{CARD_BG}" stroke="{BORDER}"/>\n'
        f'  <rect x="14" y="0" width="{w*0.28:.0f}" height="2" rx="1" fill="url(#ac)"/>\n'
        f'  <text class="hd" x="20" y="32">{esc(title)}</text>\n'
    )


def svg_close():
    return "</svg>\n"


def fmt(n):
    n = int(n)
    if n >= 1000:
        return f"{n/1000:.1f}k".replace(".0k", "k")
    return str(n)


# ─────────────────────────── 统计卡 ───────────────────────────
def build_stats(user):
    repos = user["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    forks = sum(r["forkCount"] for r in repos)
    cc = user["contributionsCollection"]

    commits = cc["totalCommitContributions"]
    prs = cc["totalPullRequestContributions"]
    issues = cc["totalIssueContributions"]
    followers = user["followers"]["totalCount"]

    # 加权排名（百分位近似）
    score = (
        stars * 1.0
        + commits * 0.15
        + prs * 1.2
        + issues * 0.8
        + followers * 2.5
        + len(repos) * 0.8
    )
    if score >= 900:
        rank, rank_c = "S", PINK
    elif score >= 450:
        rank, rank_c = "A+", PURPLE
    elif score >= 220:
        rank, rank_c = "A", CYAN
    elif score >= 90:
        rank, rank_c = "B+", GREEN
    else:
        rank, rank_c = "B", DIM

    w, h = 470, 190
    s = svg_open(w, h, "GitHub Stats")

    items = [
        ("★", "Total Stars", fmt(stars), PINK),
        ("⑂", "Forks", fmt(forks), PURPLE),
        ("◉", "Commits (1y)", fmt(commits), CYAN),
        ("⇅", "Pull Requests", fmt(prs), GREEN),
        ("◎", "Issues", fmt(issues), CYAN),
        ("♡", "Followers", fmt(followers), PINK),
    ]

    x0, y0 = 30, 62
    rowh = 42
    for i, (icon, label, val, color) in enumerate(items):
        col = i % 2
        row = i // 2
        x = x0 + col * 220
        y = y0 + row * rowh
        s += (
            f'  <text x="{x}" y="{y}" font-size="15" fill="{color}" '
            f'font-family="{MONO}">{esc(icon)}</text>\n'
            f'  <text class="t vl" x="{x+22}" y="{y}" fill="{TEXT}">{esc(val)}</text>\n'
            f'  <text class="t lb" x="{x+22}" y="{y+14}">{esc(label)}</text>\n'
        )

    # 排名徽章
    s += (
        f'  <g transform="translate({w-92}, 52)">\n'
        f'    <rect x="0" y="0" width="66" height="66" rx="10" '
        f'fill="none" stroke="{rank_c}" stroke-opacity="0.45"/>\n'
        f'    <text x="33" y="26" text-anchor="middle" class="t lb">RANK</text>\n'
        f'    <text x="33" y="52" text-anchor="middle" font-family="{MONO}" '
        f'font-size="22" font-weight="700" fill="{rank_c}">{esc(rank)}</text>\n'
        f'  </g>\n'
    )
    s += svg_close()
    return s


# ─────────────────────────── 语言卡 ───────────────────────────
def build_langs(user):
    repos = user["repositories"]["nodes"]
    agg = {}
    for r in repos:
        edges = (r.get("languages") or {}).get("edges") or []
        for e in edges:
            name = e["node"]["name"]
            color = e["node"].get("color") or MUTED
            agg[name] = agg.get(name, 0) + e["size"]
        if not edges and r.get("primaryLanguage"):
            pl = r["primaryLanguage"]
            agg[pl["name"]] = agg.get(pl["name"], 0) + max(r.get("diskUsage") or 1, 1) * 1024

    total = sum(agg.values()) or 1
    top = sorted(agg.items(), key=lambda kv: kv[1], reverse=True)[:7]
    if not top:
        top = [("N/A", 1)]

    w, h = 470, 190
    s = svg_open(w, h, "Most Used Languages")

    # 顶部横条
    bar_w = w - 40
    x = 20
    colors = [CYAN, PURPLE, PINK, GREEN, "#fbbf24", "#60a5fa", "#a78bfa"]
    for i, (name, size) in enumerate(top):
        pct = size / total
        seg = bar_w * pct
        s += (
            f'  <rect x="{x:.2f}" y="48" width="{max(seg-1.5,1):.2f}" height="9" rx="4.5" '
            f'fill="{colors[i % len(colors)]}"/>\n'
        )
        x += seg

    # 图例（2 列）
    x0, y0 = 24, 92
    colw, rowh = 220, 26
    for i, (name, size) in enumerate(top):
        pct = size / total * 100
        col = i % 2
        row = i // 2
        px = x0 + col * colw
        py = y0 + row * rowh
        c = colors[i % len(colors)]
        s += (
            f'  <circle cx="{px}" cy="{py-4}" r="5" fill="{c}"/>\n'
            f'  <text class="t vl" x="{px+14}" y="{py}" font-size="12.5">{esc(name)}</text>\n'
            f'  <text class="m" x="{px+colw-40}" y="{py}" font-size="11.5" '
            f'fill="{MUTED}" text-anchor="end">{pct:.1f}%</text>\n'
        )
    s += svg_close()
    return s


# ─────────────────────────── 连续提交卡 ───────────────────────────
def build_streak(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = []
    for wk in cal["weeks"]:
        for d in wk["contributionDays"]:
            days.append((d["date"], d["contributionCount"]))
    days.sort()

    cur_streak = 0
    for _, c in reversed(days):
        if c > 0:
            cur_streak += 1
        else:
            break

    longest = 0
    run = 0
    for _, c in days:
        if c > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    total = cal["totalContributions"]

    w, h = 470, 162
    s = svg_open(w, h, "Contribution Streak")

    cols = [
        ("CURRENT STREAK", cur_streak, PINK),
        ("LONGEST STREAK", longest, PURPLE),
        ("TOTAL (1Y)", total, CYAN),
    ]
    for i, (label, val, color) in enumerate(cols):
        cx = 20 + i * 152
        s += (
            f'  <g transform="translate({cx}, 46)">\n'
            f'    <rect x="0" y="0" width="140" height="86" rx="10" '
            f'fill="{color}" fill-opacity="0.05" stroke="{color}" stroke-opacity="0.22"/>\n'
            f'    <text x="70" y="26" text-anchor="middle" class="t lb" '
            f'font-size="9.5" fill="{color}" fill-opacity="0.9">{esc(label)}</text>\n'
            f'    <text x="70" y="66" text-anchor="middle" font-family="{MONO}" '
            f'font-size="30" font-weight="700" fill="{color}">{esc(val)}</text>\n'
            f'  </g>\n'
        )

    s += (
        f'  <text class="t lb" x="20" y="{h-12}" font-size="9.5">'
        f'Updated {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")} UTC</text>\n'
    )
    s += svg_close()
    return s


# ─────────────────────────── 活跃度曲线 ───────────────────────────
def build_activity(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = []
    for wk in cal["weeks"]:
        for d in wk["contributionDays"]:
            days.append((d["date"], d["contributionCount"]))
    days.sort()
    days = days[-180:]  # 最近 180 天

    w, h = 900, 246
    s = svg_open(w, h, "Contribution Activity")

    pad_l, pad_r, pad_t, pad_b = 34, 24, 62, 52
    iw = w - pad_l - pad_r
    ih = h - pad_t - pad_b
    mx = max((c for _, c in days), default=1) or 1
    n = len(days)

    def px(i):
        return pad_l + (iw * i / max(n - 1, 1))

    def py(v):
        return pad_t + ih - (ih * (v / mx))

    # 水平网格 + 刻度
    for k in range(5):
        gy = pad_t + ih * k / 4
        val = round(mx * (4 - k) / 4)
        s += (
            f'  <line x1="{pad_l}" y1="{gy:.1f}" x2="{w-pad_r}" y2="{gy:.1f}" '
            f'stroke="{BORDER}" stroke-dasharray="3 4"/>\n'
            f'  <text class="t" x="{pad_l-8}" y="{gy+4:.1f}" text-anchor="end" '
            f'font-size="9.5" fill="{MUTED}">{val}</text>\n'
        )

    # 面积
    pts = [(px(i), py(c)) for i, (_, c) in enumerate(days)]
    if pts:
        area = f"M {pts[0][0]:.1f},{pad_t+ih:.1f} "
        area += " ".join(f"L {x:.1f},{y:.1f}" for x, y in pts)
        area += f" L {pts[-1][0]:.1f},{pad_t+ih:.1f} Z"
        s += f'  <path d="{area}" fill="url(#area)"/>\n'

        line = f"M {pts[0][0]:.1f},{pts[0][1]:.1f} "
        line += " ".join(f"L {x:.1f},{y:.1f}" for x, y in pts[1:])
        s += f'  <path d="{line}" fill="none" stroke="url(#ac)" stroke-width="2" stroke-linejoin="round"/>\n'

        # 高亮点
        peak_i = max(range(len(days)), key=lambda i: days[i][1])
        s += f'  <circle cx="{pts[peak_i][0]:.1f}" cy="{pts[peak_i][1]:.1f}" r="3.5" fill="{PINK}"/>\n'

    # X 轴月份
    seen = set()
    for i, (dstr, _) in enumerate(days):
        try:
            dt = datetime.strptime(dstr, "%Y-%m-%d")
        except ValueError:
            continue
        key = (dt.year, dt.month)
        if key not in seen and dt.day <= 7:
            seen.add(key)
            s += (
                f'  <text class="t" x="{px(i):.1f}" y="{h-30}" text-anchor="middle" '
                f'font-size="9.5" fill="{MUTED}">{dt.strftime("%b")}</text>\n'
            )

    total = sum(c for _, c in days)
    s += (
        f'  <text class="t lb" x="{w-pad_r}" y="{h-10}" text-anchor="end" font-size="10">'
        f'Last {n} days · {total} contributions</text>\n'
    )
    s += svg_close()
    return s


# ─────────────────────────── main ───────────────────────────
def main():
    if not TOKEN:
        print("缺少 GITHUB_TOKEN", file=sys.stderr)
        return 1

    data = gql(QUERY, {"login": LOGIN})
    user = data["user"]
    if not user:
        print(f"用户不存在: {LOGIN}", file=sys.stderr)
        return 1

    os.makedirs(OUT, exist_ok=True)
    cards = {
        "stats.svg": build_stats(user),
        "langs.svg": build_langs(user),
        "streak.svg": build_streak(user),
        "activity.svg": build_activity(user),
    }
    for name, content in cards.items():
        path = os.path.join(OUT, name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print(f"  ✓ {path}  ({len(content)} bytes)")

    print(f"\n完成：{len(cards)} 张卡片")
    return 0


if __name__ == "__main__":
    sys.exit(main())
