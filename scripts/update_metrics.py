#!/usr/bin/env python3
"""
Auto-updates assets/metrics-dashboard.svg using live GitHub GraphQL data
for prashansha-31 in the GitHub Dark Emerald & Sky Blue theme.
"""
import json
import math
import os
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

USERNAME = "prashansha-31"
ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
IST = timezone(timedelta(hours=5, minutes=30))

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        name
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
        defaultBranchRef {
          target {
            ... on Commit {
              history(first: 30) {
                totalCount
                nodes { committedDate }
              }
            }
          }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount weekday }
        }
      }
    }
  }
}
"""

LANG_PALETTE = {
    "Jupyter Notebook": "#da5b0b",
    "TypeScript": "#3178c6",
    "Python": "#3572a5",
    "JavaScript": "#f1e05a",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
}


def fetch_github_data(token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-profile-updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(f"GraphQL errors: {payload['errors']}")
    return payload["data"]["user"]


def compute_stats(user: dict) -> dict:
    langs = defaultdict(int)
    hour_counts = [0] * 24
    weekday_counts = [0] * 7
    total_commits = 0

    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            langs[edge["node"]["name"]] += edge["size"]
        ref = repo.get("defaultBranchRef")
        if ref and ref.get("target") and ref["target"].get("history"):
            hist = ref["target"]["history"]
            total_commits += hist["totalCount"]
            for c in hist["nodes"]:
                dt = datetime.fromisoformat(c["committedDate"].replace("Z", "+00:00")).astimezone(IST)
                hour_counts[dt.hour] += 1
                weekday_counts[(dt.weekday() + 1) % 7] += 1

    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]

    longest_streak = 0
    cur = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            longest_streak = max(longest_streak, cur)
        else:
            cur = 0

    curr_streak = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            curr_streak += 1
        elif curr_streak > 0:
            break

    total_bytes = sum(langs.values()) or 1
    top_langs = [
        (name, round(sz * 100.0 / total_bytes, 1), LANG_PALETTE.get(name, "#39d353"))
        for name, sz in sorted(langs.items(), key=lambda x: x[1], reverse=True)[:6]
    ]

    return {
        "repo_count": user["repositories"]["totalCount"],
        "total_commits": total_commits,
        "total_contributions": cal["totalContributions"],
        "curr_streak": curr_streak,
        "longest_streak": longest_streak,
        "hour_counts": hour_counts,
        "weekday_counts": weekday_counts,
        "top_langs": top_langs,
        "weeks": weeks,
    }


def render_metrics_dashboard(st: dict) -> str:
    pulse_squares = []
    sq_colors = ["#0e4429", "#0e4429", "#006d32", "#006d32", "#26a641", "#26a641", "#26a641", "#39d353",
                 "#39d353", "#39d353", "#26a641", "#39d353", "#39d353", "#26a641", "#39d353", "#39d353"]
    for i in range(16):
        col = sq_colors[i]
        delay = round(i * 0.14, 2)
        pulse_squares.append(
            f'<rect x="{375 + i*14}" y="52" width="10" height="10" rx="2" fill="{col}">'
            f'<animate attributeName="opacity" values="0.5;1;0.5" dur="2.8s" begin="{delay}s" repeatCount="indefinite"/>'
            f"</rect>"
        )

    gauges = [
        ("Deep Learning", 96, "#39d353", 725),
        ("Audio &amp; Voice", 95, "#39d353", 845),
        ("Agentic AI", 94, "#2ea043", 965),
        ("Full-Stack", 92, "#58a6ff", 1085),
    ]
    gauges_svg = []
    r_g = 30
    circ = round(2 * math.pi * r_g, 2)
    for idx, (label, pct, col, gx) in enumerate(gauges):
        offset = round(circ * (1 - pct / 100.0), 2)
        gauges_svg.append(
            f'<g transform="translate({gx}, 102)">'
            f'<circle cx="0" cy="0" r="{r_g}" stroke="#21262d" stroke-width="5.5" fill="#0d1117"/>'
            f'<circle cx="0" cy="0" r="{r_g}" stroke="{col}" stroke-width="5.5" fill="none" stroke-linecap="round" '
            f'stroke-dasharray="{circ}" stroke-dashoffset="{offset}" transform="rotate(-90)">'
            f'<animate attributeName="stroke-dashoffset" values="{circ};{offset};{offset}" keyTimes="0;0.35;1" dur="6s" begin="{idx*0.25}s" repeatCount="indefinite"/>'
            f"</circle>"
            f'<text x="0" y="6" text-anchor="middle" fill="{col}" font-size="16" font-weight="700" class="mono">{pct}</text>'
            f'<text x="0" y="50" text-anchor="middle" fill="#8b949e" font-size="11.5" font-weight="500" class="sans">{label}</text>'
            f"</g>"
        )

    max_hr = max(st["hour_counts"]) or 1
    hour_bars = []
    for hr, cnt in enumerate(st["hour_counts"]):
        bx = 36 + hr * 25.5
        bh = int((cnt / max_hr) * 76) if cnt > 0 else 4
        by = 330 - bh
        col = "#39d353" if cnt >= 10 else ("#26a641" if cnt >= 4 else ("#006d32" if cnt > 0 else "#21262d"))
        if cnt > 0:
            hour_bars.append(
                f'<rect x="{bx:.1f}" y="{by}" width="10" height="{bh}" rx="3.5" fill="{col}">'
                f'<animate attributeName="opacity" values="0.72;1;0.72" dur="{round(2.2+(hr%5)*0.4,2)}s" repeatCount="indefinite"/>'
                f"</rect>"
                f'<text x="{bx+5:.1f}" y="{by-5}" text-anchor="middle" fill="#7ee787" font-size="9.5" class="mono">{cnt}</text>'
            )
        else:
            hour_bars.append(f'<rect x="{bx:.1f}" y="{by}" width="10" height="4" rx="2" fill="{col}"/>')
        hour_bars.append(f'<text x="{bx+5:.1f}" y="346" text-anchor="middle" fill="#8b949e" font-size="9" class="mono">{hr:02d}</text>')

    day_names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    max_wd = max(st["weekday_counts"]) or 1
    day_bars = []
    for wd, name in enumerate(day_names):
        cnt = st["weekday_counts"][wd]
        bx = 42 + wd * 38
        bh = int((cnt / max_wd) * 62) if cnt > 0 else 4
        by = 466 - bh
        col = "#39d353" if cnt >= 19 else ("#26a641" if cnt >= 15 else "#006d32")
        day_bars.append(
            f'<rect x="{bx}" y="{by}" width="14" height="{bh}" rx="4" fill="{col}">'
            f'<animate attributeName="opacity" values="0.76;1;0.76" dur="{round(2.4+wd*0.3,2)}s" repeatCount="indefinite"/>'
            f"</rect>"
            f'<text x="{bx+7}" y="{by-5}" text-anchor="middle" fill="#7ee787" font-size="10" class="mono">{cnt}</text>'
            f'<text x="{bx+7}" y="482" text-anchor="middle" fill="#8b949e" font-size="10" class="sans">{name}</text>'
        )

    lang_bars = []
    for idx, (lname, pct, _) in enumerate(st["top_langs"][:4]):
        ly = 408 + idx * 24
        bw = max(8, int((pct / 100.0) * 165))
        short_name = "Jupyter" if lname == "Jupyter Notebook" else lname
        lang_bars.append(
            f'<text x="412" y="{ly+10}" text-anchor="end" fill="#c9d1d9" font-size="11.5" class="sans">{short_name}</text>'
            f'<rect x="422" y="{ly}" width="165" height="11" rx="5.5" fill="#161b22"/>'
            f'<rect x="422" y="{ly}" width="{bw}" height="11" rx="5.5" fill="#2ea043">'
            f'<animate attributeName="width" values="0;{bw};{bw}" keyTimes="0;0.3;1" dur="6.5s" begin="{idx*0.2}s" repeatCount="indefinite"/>'
            f"</rect>"
            f'<text x="596" y="{ly+10}" fill="#8b949e" font-size="11" class="mono">{pct}%</text>'
        )

    iso_blocks = []
    origin_x, origin_y = 842, 282
    dx_w, dy_w = 14.2, 7.6
    dx_d, dy_d = -12.6, 6.8
    tw, th = 12.0, 6.4
    for wi, w in enumerate(st["weeks"][-18:]):
        for di, day in enumerate(w["contributionDays"]):
            cnt = day["contributionCount"]
            cx = origin_x + wi * dx_w + di * dx_d
            cy = origin_y + wi * dy_w + di * dy_d
            if cnt == 0:
                h, top_c, left_c, right_c = 3.0, "#ebedf0", "#c8ccd0", "#d8dce0"
            elif cnt <= 3:
                h, top_c, left_c, right_c = 11.0, "#9be9a8", "#7bc989", "#65b574"
            elif cnt <= 8:
                h, top_c, left_c, right_c = 20.0, "#40c463", "#2ea043", "#238636"
            elif cnt <= 16:
                h, top_c, left_c, right_c = 31.0, "#30a14e", "#217a3a", "#196127"
            else:
                h, top_c, left_c, right_c = 44.0, "#39d353", "#26a641", "#006d32"
            p_top = f"{cx:.1f},{cy-h-th:.1f} {cx+tw:.1f},{cy-h:.1f} {cx:.1f},{cy-h+th:.1f} {cx-tw:.1f},{cy-h:.1f}"
            p_left = f"{cx-tw:.1f},{cy-h:.1f} {cx:.1f},{cy-h+th:.1f} {cx:.1f},{cy+th:.1f} {cx-tw:.1f},{cy:.1f}"
            p_right = f"{cx+tw:.1f},{cy-h:.1f} {cx:.1f},{cy-h+th:.1f} {cx:.1f},{cy+th:.1f} {cx+tw:.1f},{cy:.1f}"
            anim = ""
            if cnt > 0:
                delay = round(((wi * 0.11 + di * 0.09) % 2.4), 2)
                anim = f'<animateTransform attributeName="transform" type="translate" values="0 0; 0 -4; 0 0" dur="3.4s" begin="{delay}s" repeatCount="indefinite"/>'
            iso_blocks.append(
                f"<g>{anim}"
                f'<polygon points="{p_left}" fill="{left_c}" stroke="#0d1117" stroke-width="0.4"/>'
                f'<polygon points="{p_right}" fill="{right_c}" stroke="#0d1117" stroke-width="0.4"/>'
                f'<polygon points="{p_top}" fill="{top_c}" stroke="#0d1117" stroke-width="0.4"/>'
                f"</g>"
            )

    tech_pills = [
        ("PyTorch", "#ee4c2c"), ("Python", "#3572a5"), ("FastAPI", "#009688"), ("TypeScript", "#3178c6"),
        ("React 19", "#61dafb"), ("Jupyter", "#da5b0b"), ("Resemblyzer", "#39d353"), ("Groq LPU", "#f55036"),
        ("Gemini AI", "#58a6ff"), ("Docker", "#2496ed"), ("Firebase", "#ffca28"), ("Scikit-Learn", "#f7931e"),
        ("Flask", "#c9d1d9"), ("Vite", "#646cff"), ("C++ / IoT", "#f34b7d"), ("Git", "#f05032"),
    ]
    pills_svg = []
    px, py = 34, 540
    for idx, (tname, tcol) in enumerate(tech_pills):
        pw = max(68, len(tname) * 8 + 22)
        if px + pw > 635:
            px = 34
            py += 32
        pills_svg.append(
            f'<g transform="translate({px}, {py})">'
            f'<rect width="{pw}" height="24" rx="6" fill="#161b22" stroke="#30363d" stroke-width="1"/>'
            f'<circle cx="11" cy="12" r="3.2" fill="{tcol}">'
            f'<animate attributeName="opacity" values="0.55;1;0.55" dur="{round(2.4+(idx%4)*0.5,2)}s" repeatCount="indefinite"/>'
            f"</circle>"
            f'<text x="{pw/2 + 5:.1f}" y="16" text-anchor="middle" fill="#c9d1d9" font-size="11" font-weight="500" class="mono">{tname}</text>'
            f"</g>"
        )
        px += pw + 8

    seg_x, seg_total_w = 682.0, 468.0
    seg_rects, seg_legend = [], []
    for idx, (lname, pct, col) in enumerate(st["top_langs"]):
        sw = max(6.0, round(seg_total_w * (pct / 100.0), 1))
        seg_rects.append(f'<rect x="{seg_x:.1f}" y="532" width="{sw:.1f}" height="10" rx="2" fill="{col}"/>')
        seg_x += sw + 2
        lx = 684 + (idx % 3) * 162
        ly = 562 + (idx // 3) * 20
        short_name = "Jupyter NB" if lname == "Jupyter Notebook" else lname
        seg_legend.append(
            f'<circle cx="{lx}" cy="{ly-4}" r="4" fill="{col}"/>'
            f'<text x="{lx+10}" y="{ly}" fill="#c9d1d9" font-size="11.5" class="sans">{short_name} <tspan fill="#8b949e">{pct}%</tspan></text>'
        )

    return f'''<svg width="1200" height="650" viewBox="0 0 1200 650" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="progBar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#238636"/>
      <stop offset="50%" stop-color="#39d353"/>
      <stop offset="100%" stop-color="#58a6ff"/>
    </linearGradient>
  </defs>
  <style>
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; }}
    @keyframes spinHalo {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    .halo {{ transform-origin: 72px 72px; animation: spinHalo 22s linear infinite; }}
  </style>
  <rect x="1.5" y="1.5" width="1197" height="647" rx="14" fill="#0d1117" stroke="#30363d" stroke-width="1.2"/>
  <line x1="658" y1="24" x2="658" y2="626" stroke="#21262d" stroke-width="1"/>
  <circle cx="72" cy="72" r="35" stroke="#39d353" stroke-opacity="0.65" stroke-width="1.6" stroke-dasharray="10 6" class="halo"/>
  <circle cx="72" cy="72" r="28" fill="#161b22" stroke="#30363d" stroke-width="1.5"/>
  <text x="72" y="79" text-anchor="middle" fill="#58a6ff" font-size="19" font-weight="800" class="mono">PM</text>
  <text x="124" y="56" fill="#58a6ff" font-size="22" font-weight="700" class="sans">Prashansha Maheshwari</text>
  <text x="124" y="78" fill="#8b949e" font-size="13" class="mono">@prashansha-31 · GitHub Metrics</text>
  <text x="124" y="100" fill="#8b949e" font-size="12" class="sans">Joined GitHub Nov 2024   ·   GLA University CSE (AI &amp; ML)</text>
  {"".join(pulse_squares)}
  <text x="375" y="78" fill="#8b949e" font-size="11.5" class="mono">Contributed to {st["repo_count"]} repositories</text>
  <g font-size="12.5" class="sans">
    <text x="36" y="138" fill="#58a6ff" font-weight="600">{st["repo_count"]} Public Repositories</text>
    <text x="245" y="138" fill="#c9d1d9">{st["total_commits"]}+ Repo Commits</text>
    <text x="455" y="138" fill="#39d353">{st["total_contributions"]} Yearly Contributions</text>
    <text x="36" y="162" fill="#8b949e">PyTorch · FastAPI · React 19</text>
    <text x="245" y="162" fill="#8b949e">Voice &amp; Audio Deep Learning</text>
    <text x="455" y="162" fill="#8b949e">Agentic AI Systems</text>
  </g>
  <line x1="34" y1="180" x2="634" y2="180" stroke="#21262d" stroke-width="1"/>
  <text x="36" y="206" fill="#58a6ff" font-size="14.5" font-weight="600" class="sans">Coding habits and recent activity</text>
  <text x="335" y="230" text-anchor="middle" fill="#58a6ff" font-size="12.5" font-weight="500" class="sans">Commit activity per time of the day (IST)</text>
  <line x1="34" y1="330" x2="638" y2="330" stroke="#21262d" stroke-width="1"/>
  {"".join(hour_bars)}
  <text x="168" y="382" text-anchor="middle" fill="#58a6ff" font-size="12.5" font-weight="500" class="sans">Commit activity per day</text>
  <line x1="36" y1="466" x2="302" y2="466" stroke="#21262d" stroke-width="1"/>
  {"".join(day_bars)}
  <text x="498" y="382" text-anchor="middle" fill="#58a6ff" font-size="12.5" font-weight="500" class="sans">Language activity</text>
  {"".join(lang_bars)}
  <line x1="34" y1="502" x2="634" y2="502" stroke="#21262d" stroke-width="1"/>
  <text x="36" y="526" fill="#58a6ff" font-size="14.5" font-weight="600" class="sans">Mastered technologies and topics</text>
  {"".join(pills_svg)}
  <text x="682" y="46" fill="#58a6ff" font-size="14.5" font-weight="600" class="sans">Engineering focus</text>
  <text x="1164" y="46" text-anchor="end" fill="#8b949e" font-size="11.5" class="mono">github.com/prashansha-31</text>
  {"".join(gauges_svg)}
  <line x1="682" y1="172" x2="1166" y2="172" stroke="#21262d" stroke-width="1"/>
  <text x="682" y="198" fill="#58a6ff" font-size="14.5" font-weight="600" class="sans">Contributions calendar</text>
  <text x="1166" y="198" text-anchor="end" fill="#c9d1d9" font-size="11.5" class="mono">Current streak {st["curr_streak"]} days · Max {st["longest_streak"]}d</text>
  <text x="1166" y="216" text-anchor="end" fill="#8b949e" font-size="11" class="mono">{st["total_contributions"]} contributions (12 mo)</text>
  {"".join(iso_blocks)}
  <line x1="682" y1="494" x2="1166" y2="494" stroke="#21262d" stroke-width="1"/>
  <text x="924" y="518" text-anchor="middle" fill="#58a6ff" font-size="13" font-weight="500" class="sans">Most used languages</text>
  {"".join(seg_rects)}
  {"".join(seg_legend)}
  <rect x="682" y="594" width="484" height="36" rx="8" fill="#161b22" stroke="#21262d" stroke-width="1"/>
  <text x="696" y="616" fill="#c9d1d9" font-size="11.2" font-weight="500" class="mono">Active Track: Voice Biometrics · Audio DL · Agents</text>
  <rect x="1064" y="608" width="90" height="8" rx="4" fill="#21262d"/>
  <rect x="1064" y="608" width="76" height="8" rx="4" fill="url(#progBar)">
    <animate attributeName="width" values="18;78;78" keyTimes="0;0.4;1" dur="5.5s" repeatCount="indefinite"/>
  </rect>
</svg>'''


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN environment variable is required.")
    user = fetch_github_data(token)
    st = compute_stats(user)
    os.makedirs(ASSETS_DIR, exist_ok=True)
    with open(os.path.join(ASSETS_DIR, "metrics-dashboard.svg"), "w", encoding="utf-8") as f:
        f.write(render_metrics_dashboard(st) + "\n")
    print("Updated metrics-dashboard.svg successfully.")


if __name__ == "__main__":
    main()
