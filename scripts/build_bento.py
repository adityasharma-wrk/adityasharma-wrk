#!/usr/bin/env python3
"""
Defense-Tech Bento Grid Generator for adityasharma-wrk.
Inspired by Apple/Spotify Bento architecture (900px grid, 8px gutters,
continuous-curvature squircles, individually clickable SVG cards) fused
with Cel-Shaded Military Anime / Anduril / Palantir / Lockheed aesthetics.
"""

import html
import json
import os
import urllib.request
from datetime import datetime, timedelta

USERNAME = os.environ.get("GITHUB_USERNAME", "adityasharma-wrk")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = "assets/bento"


def sq_path(x: float, y: float, w: float, h: float, r: float) -> str:
    """Continuous-curvature Apple-style squircle SVG path."""
    r = min(r, w / 2.0, h / 2.0)
    k = r * 0.14  # superellipse tension handle
    return (
        f"M {x + r:.1f} {y:.1f} "
        f"L {x + w - r:.1f} {y:.1f} "
        f"C {x + w - k:.1f} {y:.1f}, {x + w:.1f} {y + k:.1f}, {x + w:.1f} {y + r:.1f} "
        f"L {x + w:.1f} {y + h - r:.1f} "
        f"C {x + w:.1f} {y + h - k:.1f}, {x + w - k:.1f} {y + h:.1f}, {x + w - r:.1f} {y + h:.1f} "
        f"L {x + r:.1f} {y + h:.1f} "
        f"C {x + k:.1f} {y + h:.1f}, {x:.1f} {y + h - k:.1f}, {x:.1f} {y + h - r:.1f} "
        f"L {x:.1f} {y + r:.1f} "
        f"C {x:.1f} {y + k:.1f}, {x + k:.1f} {y:.1f}, {x + r:.1f} {y:.1f} Z"
    )


def fetch_github_data(username: str, token: str):
    if not token:
        return None
    query = """
    query($login: String!) {
      user(login: $login) {
        name
        login
        followers { totalCount }
        repositories(first: 100, privacy: PUBLIC) { totalCount }
        repositoriesContributedTo(first: 100, contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) { totalCount }
        pullRequests(first: 6, orderBy: {field: CREATED_AT, direction: DESC}) {
          totalCount
          nodes {
            title
            state
            number
            repository { nameWithOwner }
          }
        }
        contributionsCollection {
          totalCommitContributions
          totalIssueContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                weekday
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "adityasharma-bento-sync",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    return raw["data"]["user"]


def fallback_data():
    today = datetime.utcnow().date()
    start = today - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)
    weeks = []
    cur = start
    while cur <= today:
        days = []
        for wd in range(7):
            if cur > today:
                break
            days.append({"date": cur.isoformat(), "contributionCount": 0, "weekday": wd})
            cur += timedelta(days=1)
        weeks.append({"contributionDays": days})
    return {
        "name": "Aditya Sharma",
        "login": USERNAME,
        "followers": {"totalCount": 1},
        "repositories": {"totalCount": 26},
        "repositoriesContributedTo": {"totalCount": 9},
        "pullRequests": {
            "totalCount": 19,
            "nodes": [
                {"title": "Fix PR in openMF/web-app", "state": "OPEN", "number": 4641, "repository": {"nameWithOwner": "openMF/web-app"}},
                {"title": "Merged PR in sugarlabs/musicblocks", "state": "MERGED", "number": 11323, "repository": {"nameWithOwner": "sugarlabs/musicblocks"}},
                {"title": "Patch in apache/superset", "state": "OPEN", "number": 1, "repository": {"nameWithOwner": "apache/superset"}},
                {"title": "Tool replay in AgentReplay", "state": "MERGED", "number": 12, "repository": {"nameWithOwner": "adityasharma-wrk/AgentReplay"}},
            ],
        },
        "contributionsCollection": {
            "totalCommitContributions": 12,
            "totalIssueContributions": 2,
            "contributionCalendar": {
                "totalContributions": 63,
                "weeks": weeks,
            },
        },
    }


def compute_stats(calendar):
    all_days = [d for w in calendar["weeks"] for d in w["contributionDays"]]
    total = calendar.get("totalContributions", sum(d["contributionCount"] for d in all_days))
    active_days = sum(1 for d in all_days if d["contributionCount"] > 0)
    max_count = max((d["contributionCount"] for d in all_days), default=1)

    longest = 0
    run = 0
    for d in all_days:
        if d["contributionCount"] > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0
    current = 0
    for d in reversed(all_days):
        if d["contributionCount"] > 0:
            current += 1
        elif current > 0:
            break
    streak = max(current, longest)

    # Monthly buckets (last 6 months)
    monthly = {}
    for d in all_days:
        ym = d["date"][:7]
        monthly[ym] = monthly.get(ym, 0) + d["contributionCount"]
    sorted_months = sorted(monthly.items())[-6:]
    return total, active_days, streak, current, max_count, sorted_months


def render_bento_stats(user) -> str:
    """50% Loud Electric Cobalt/Obsidian Bento Tile (450x340 with 8px gutter)."""
    cal = user["contributionsCollection"]["contributionCalendar"]
    total, active_days, streak, current, _, months = compute_stats(cal)
    prs = user["pullRequests"]["totalCount"]
    repos = user["repositories"]["totalCount"]
    contrib_repos = user["repositoriesContributedTo"]["totalCount"]

    # 6-month bar chart
    max_m = max((v for _, v in months), default=1) or 1
    bars = []
    for i, (ym, val) in enumerate(months):
        bx = 34 + i * 64
        bh = max(10, int((val / max_m) * 68))
        by = 224 - bh
        m_lbl = datetime.strptime(ym + "-01", "%Y-%m-%d").strftime("%b").upper()
        fill = "#f59e0b" if i == len(months) - 1 else "#38bdf8"
        bars.append(
            f'<path d="{sq_path(bx, by, 44, bh, 8)}" fill="{fill}"/>'
            f'<text x="{bx + 22}" y="242" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" fill="#94a3b8">{m_lbl}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="450" height="340" viewBox="0 0 450 340" fill="none">
  <defs>
    <radialGradient id="sGlow" cx="85%" cy="15%" r="70%">
      <stop offset="0%" stop-color="#0284c7" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#0b1020" stop-opacity="0"/>
    </radialGradient>
    <style>
      .disp {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    </style>
  </defs>
  <!-- 8px transparent gutter -> card at (8,8,434,324) -->
  <path d="{sq_path(8, 8, 434, 324, 30)}" fill="#0c1222" stroke="#1e3a5f" stroke-width="1.5"/>
  <path d="{sq_path(8, 8, 434, 324, 30)}" fill="url(#sGlow)"/>

  <!-- Decorative Radar Arcs -->
  <circle cx="386" cy="64" r="56" stroke="#38bdf8" stroke-opacity="0.16" stroke-width="1.2"/>
  <circle cx="386" cy="64" r="34" stroke="#38bdf8" stroke-opacity="0.22" stroke-width="1.2"/>

  <text x="34" y="44" class="mono" font-size="10.5" font-weight="700" fill="#38bdf8" letter-spacing="1.4">GITHUB TELEMETRY // LIVE</text>
  <text x="34" y="106" class="disp" font-size="60" font-weight="900" fill="#f8fafc" letter-spacing="-2">{total:,}</text>
  <text x="34" y="132" class="disp" font-size="15.5" font-weight="700" fill="#cbd5e1">contributions synced</text>
  <text x="34" y="150" class="mono" font-size="10" fill="#64748b">LAST 6 MONTHS VELOCITY</text>

  <!-- Monthly Bar Chart -->
  {"".join(bars)}

  <!-- Bottom 3 Concentric Sub-Tiles -->
  <path d="{sq_path(28, 258, 124, 54, 14)}" fill="#131c31" stroke="#1e293b" stroke-width="1"/>
  <text x="42" y="278" class="mono" font-size="9" fill="#64748b">PULL REQUESTS</text>
  <text x="42" y="301" class="disp" font-size="20" font-weight="800" fill="#f8fafc">{prs}</text>

  <path d="{sq_path(163, 258, 124, 54, 14)}" fill="#131c31" stroke="#1e293b" stroke-width="1"/>
  <text x="177" y="278" class="mono" font-size="9" fill="#64748b">PUBLIC REPOS</text>
  <text x="177" y="301" class="disp" font-size="20" font-weight="800" fill="#38bdf8">{repos}</text>

  <path d="{sq_path(298, 258, 124, 54, 14)}" fill="#131c31" stroke="#1e293b" stroke-width="1"/>
  <text x="312" y="278" class="mono" font-size="9" fill="#64748b">CONTRIBUTED</text>
  <text x="312" y="301" class="disp" font-size="20" font-weight="800" fill="#f59e0b">{contrib_repos}</text>
</svg>
"""


def render_bento_streak(user) -> str:
    """50% Loud Tactical Amber/Volt Bento Tile (450x340 with 8px gutter) — inspired by ilramdhan's loud lime tile."""
    cal = user["contributionsCollection"]["contributionCalendar"]
    total, active_days, streak, current, _, _ = compute_stats(cal)
    prs = user["pullRequests"]["totalCount"]
    rank = "VANGUARD TIER-I" if total >= 150 else ("STRIKER TIER-II" if total >= 50 else "RECON TIER-III")

    # Ring gauge math (r=44, circumference ~276.46)
    pct = min(100, max(18, int((streak / 14) * 100)))
    circ = 276.46
    dash = circ * (pct / 100.0)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="450" height="340" viewBox="0 0 450 340" fill="none">
  <defs>
    <linearGradient id="voltGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#f59e0b"/>
      <stop offset="100%" stop-color="#ea580c"/>
    </linearGradient>
    <style>
      .disp {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      @keyframes pulseDot {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
      .pdot {{ animation: pulseDot 1.8s ease-in-out infinite; }}
    </style>
  </defs>

  <!-- Loud High-Contrast Tactical Amber Squircle -->
  <path d="{sq_path(8, 8, 434, 324, 30)}" fill="url(#voltGrad)" stroke="#07080c" stroke-width="1.8"/>

  <!-- Subtle Tactical Hatch Accent -->
  <path d="M 32 42 L 48 42" stroke="#090a0d" stroke-width="2.5" stroke-linecap="round"/>
  <text x="58" y="46" class="mono" font-size="10.5" font-weight="800" fill="#090a0d" letter-spacing="1.4">COMBAT STREAK // ACTIVE</text>

  <!-- Huge Bold Streak Counter -->
  <text x="34" y="138" class="disp" font-size="78" font-weight="900" fill="#090a0d" letter-spacing="-3">{streak}</text>
  <text x="132" y="106" class="disp" font-size="22" font-weight="800" fill="#090a0d">days</text>
  <text x="132" y="130" class="disp" font-size="19" font-weight="700" fill="#1c1917">peak streak.</text>

  <!-- Pill Badge -->
  <path d="{sq_path(34, 158, 196, 36, 18)}" fill="#090a0d"/>
  <circle cx="52" cy="176" r="4" fill="#10b981" class="pdot"/>
  <text x="64" y="181" class="mono" font-size="11" font-weight="800" fill="#f8fafc">{rank}</text>

  <!-- Right Side Circular Ring Gauge -->
  <g transform="translate(344, 128)">
    <circle cx="0" cy="0" r="44" stroke="#090a0d" stroke-opacity="0.18" stroke-width="11" fill="none"/>
    <circle cx="0" cy="0" r="44" stroke="#090a0d" stroke-width="11" stroke-linecap="round"
            stroke-dasharray="{dash:.1f} {circ:.1f}" transform="rotate(-90)" fill="none"/>
    <text x="0" y="6" text-anchor="middle" class="disp" font-size="24" font-weight="900" fill="#090a0d">{pct}%</text>
    <text x="0" y="66" text-anchor="middle" class="mono" font-size="9" font-weight="800" fill="#090a0d">READINESS</text>
  </g>

  <!-- Bottom Obsidian Tactical Sub-Panel -->
  <path d="{sq_path(28, 224, 394, 88, 18)}" fill="#090a0d"/>
  <text x="48" y="250" class="mono" font-size="9.5" font-weight="700" fill="#f59e0b" letter-spacing="1">OPERATOR PROFILE // SORTIE METRICS</text>
  <text x="48" y="274" class="disp" font-size="14" font-weight="700" fill="#f8fafc">Active on {active_days} days · {prs} open-source PRs</text>
  <text x="48" y="295" class="mono" font-size="10" fill="#94a3b8">CALLSIGN: @{USERNAME} · AUTO-SYNCED DAILY</text>
</svg>
"""


def render_project_pod(idx: str, name: str, sector: str, desc: str, lang: str, accent: str) -> str:
    """33.33% Clickable Anduril Hardware Pod Squircle Card (300x210 with 8px gutter)."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="300" height="210" viewBox="0 0 300 210" fill="none">
  <defs>
    <style>
      .disp {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      @keyframes ledBlink {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
      .led {{ animation: ledBlink 2.2s ease-in-out infinite; }}
    </style>
  </defs>
  <!-- 8px gutter -> card at (8,8,284,194) -->
  <path d="{sq_path(8, 8, 284, 194, 24)}" fill="#0e1118" stroke="#222733" stroke-width="1.5"/>
  <!-- Top Accent Bar -->
  <path d="{sq_path(24, 24, 46, 26, 8)}" fill="{accent}" fill-opacity="0.16" stroke="{accent}" stroke-width="1.2"/>
  <text x="47" y="41" text-anchor="middle" class="mono" font-size="11.5" font-weight="800" fill="{accent}">{idx}</text>

  <!-- Anduril LED Cluster -->
  <circle cx="244" cy="37" r="3.2" fill="#10b981" class="led"/>
  <circle cx="256" cy="37" r="3.2" fill="{accent}"/>
  <circle cx="268" cy="37" r="3.2" fill="#334155"/>

  <text x="24" y="78" class="mono" font-size="9.5" font-weight="700" fill="{accent}" letter-spacing="1">{html.escape(sector)}</text>
  <text x="24" y="106" class="disp" font-size="21" font-weight="800" fill="#f8fafc">{html.escape(name)}</text>
  <text x="24" y="130" class="disp" font-size="12.5" fill="#94a3b8">{html.escape(desc)}</text>

  <!-- Bottom Meta Row -->
  <line x1="24" y1="154" x2="276" y2="154" stroke="#1e2430" stroke-width="1"/>
  <circle cx="31" cy="176" r="4" fill="{accent}"/>
  <text x="42" y="180" class="mono" font-size="10.5" font-weight="700" fill="#cbd5e1">{html.escape(lang)}</text>
  <text x="274" y="180" text-anchor="end" class="mono" font-size="10" font-weight="700" fill="{accent}">DEPLOY ↗</text>
</svg>
"""


def render_bento_pentagon() -> str:
    """50% Compact Pentagon 5-Ring Command HQ Squircle (450x340 with 8px gutter)."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="450" height="340" viewBox="0 0 450 340" fill="none">
  <defs>
    <linearGradient id="pSweep" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.5"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </linearGradient>
    <style>
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      .ink {{ stroke: #07080c; stroke-width: 1.6; stroke-linejoin: round; }}
      @keyframes pSpin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes cDash {{ to {{ stroke-dashoffset: -20; }} }}
      .sweep {{ transform-origin: 225px 186px; animation: pSpin 5.5s linear infinite; }}
      .corr {{ stroke-dasharray: 4 4; animation: cDash 1.8s linear infinite; }}
    </style>
  </defs>
  <path d="{sq_path(8, 8, 434, 324, 30)}" fill="#0d1017" stroke="#222733" stroke-width="1.5"/>
  <text x="32" y="42" class="mono" font-size="10.5" font-weight="800" fill="#f97316" letter-spacing="1.2">PENTAGON_HQ // 5-RING COMMAND</text>

  <!-- 5 Concentric Pentagon Rings centered at (225, 186) -->
  <polygon points="225,84 322,155 285,269 165,269 128,155" fill="#323a2c" class="ink"/>
  <polygon points="225,104 303,161 273,253 177,253 147,161" fill="#1e242e" stroke="#475569" stroke-width="1.1"/>
  <polygon points="225,124 284,167 261,237 189,237 166,167" fill="#3e4735" stroke="#07080c" stroke-width="1.3"/>
  <polygon points="225,144 265,173 250,221 200,221 185,173" fill="#171c25" stroke="#38bdf8" stroke-width="1"/>
  <polygon points="225,162 248,179 239,206 211,206 202,179" fill="#0b1220" stroke="#f97316" stroke-width="1.5"/>

  <g class="sweep">
    <path d="M 225 186 L 225 164 A 22 22 0 0 1 244 175 Z" fill="url(#pSweep)"/>
    <line x1="225" y1="186" x2="225" y2="164" stroke="#38bdf8" stroke-width="1.3"/>
  </g>

  <line x1="225" y1="186" x2="225" y2="84" stroke="#38bdf8" stroke-width="1.4" class="corr"/>
  <line x1="225" y1="186" x2="322" y2="155" stroke="#10b981" stroke-width="1.4" class="corr"/>
  <line x1="225" y1="186" x2="285" y2="269" stroke="#ef4444" stroke-width="1.4" class="corr"/>
  <line x1="225" y1="186" x2="165" y2="269" stroke="#f97316" stroke-width="1.4" class="corr"/>
  <line x1="225" y1="186" x2="128" y2="155" stroke="#a855f7" stroke-width="1.4" class="corr"/>

  <text x="225" y="185" text-anchor="middle" class="mono" font-size="9" font-weight="800" fill="#f8fafc">HQ</text>
  <text x="225" y="196" text-anchor="middle" class="mono" font-size="7.5" fill="#fb923c">ADITYA</text>

  <!-- Wing Labels -->
  <text x="225" y="72" text-anchor="middle" class="mono" font-size="9.5" font-weight="800" fill="#38bdf8">01 SUPERSET</text>
  <text x="334" y="156" text-anchor="start" class="mono" font-size="9.5" font-weight="800" fill="#10b981">02 SUBMITTY</text>
  <text x="296" y="286" text-anchor="start" class="mono" font-size="9.5" font-weight="800" fill="#ef4444">03 METASPLOIT</text>
  <text x="154" y="286" text-anchor="end" class="mono" font-size="9.5" font-weight="800" fill="#f97316">04 AGENTREPLAY</text>
  <text x="116" y="156" text-anchor="end" class="mono" font-size="9.5" font-weight="800" fill="#a855f7">05 CIRCUITVERSE</text>

  <text x="225" y="314" text-anchor="middle" class="mono" font-size="9" fill="#64748b">5 ACTIVE OPEN-SOURCE SECTORS · STATUS: OPERATIONAL</text>
</svg>
"""


def render_bento_campaign(user) -> str:
    """50% Live Campaign Log + Pilot Emblem Squircle (450x340 with 8px gutter)."""
    prs = user["pullRequests"].get("nodes", [])[:4]
    rows = []
    for i, pr in enumerate(prs):
        y = 74 + i * 58
        repo = html.escape(pr["repository"]["nameWithOwner"])[:28]
        num = pr["number"]
        state = pr["state"]
        col = "#10b981" if state == "MERGED" else ("#38bdf8" if state == "OPEN" else "#f59e0b")
        rows.append(
            f'<path d="{sq_path(28, y, 394, 48, 12)}" fill="#131722" stroke="#1e2430" stroke-width="1"/>'
            f'<circle cx="46" cy="{y + 24}" r="4.5" fill="{col}"/>'
            f'<text x="62" y="{y + 20}" class="mono" font-size="11" font-weight="800" fill="#f8fafc">{repo}</text>'
            f'<text x="62" y="{y + 36}" class="mono" font-size="9" fill="#64748b">PR #{num} // STATUS: <tspan fill="{col}" font-weight="700">{state}</tspan></text>'
            f'<text x="406" y="{y + 28}" text-anchor="end" class="mono" font-size="9.5" font-weight="700" fill="{col}">[{state}]</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="450" height="340" viewBox="0 0 450 340" fill="none">
  <defs>
    <style>
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      @keyframes liveDot {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
      .ldot {{ animation: liveDot 1.4s ease-in-out infinite; }}
    </style>
  </defs>
  <path d="{sq_path(8, 8, 434, 324, 30)}" fill="#0d1017" stroke="#222733" stroke-width="1.5"/>
  <circle cx="34" cy="38" r="4" fill="#10b981" class="ldot"/>
  <text x="46" y="42" class="mono" font-size="10.5" font-weight="800" fill="#f59e0b" letter-spacing="1.2">LIVE CAMPAIGN LOG // RECENT PRs</text>

  {"".join(rows)}

  <text x="225" y="314" text-anchor="middle" class="mono" font-size="9" fill="#64748b">SYNCED VIA GITHUB GRAPHQL // @{USERNAME}</text>
</svg>
"""


def render_comms_pill(label: str, sub: str, accent: str) -> str:
    """33.33% Clickable Tactical Comms Pill Squircle (300x76 with 8px gutter)."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="300" height="76" viewBox="0 0 300 76" fill="none">
  <defs>
    <style>
      .disp {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    </style>
  </defs>
  <path d="{sq_path(8, 8, 284, 60, 20)}" fill="#0e1118" stroke="{accent}" stroke-width="1.4"/>
  <circle cx="34" cy="38" r="5" fill="{accent}"/>
  <text x="50" y="34" class="disp" font-size="15" font-weight="800" fill="#f8fafc">{html.escape(label)}</text>
  <text x="50" y="51" class="mono" font-size="9.5" fill="#94a3b8">{html.escape(sub)}</text>
  <text x="272" y="43" text-anchor="end" class="mono" font-size="14" font-weight="800" fill="{accent}">↗</text>
</svg>
"""


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    user = fetch_github_data(USERNAME, TOKEN) or fallback_data()

    # Core Live Bento Tiles
    with open(f"{OUT_DIR}/bento-stats.svg", "w", encoding="utf-8") as f:
        f.write(render_bento_stats(user))
    with open(f"{OUT_DIR}/bento-streak.svg", "w", encoding="utf-8") as f:
        f.write(render_bento_streak(user))
    with open(f"{OUT_DIR}/bento-pentagon.svg", "w", encoding="utf-8") as f:
        f.write(render_bento_pentagon())
    with open(f"{OUT_DIR}/bento-campaign.svg", "w", encoding="utf-8") as f:
        f.write(render_bento_campaign(user))

    # 6 Clickable Anduril Deployment Pod Cards (3x2 Grid)
    pods = [
        ("proj-superset.svg", "01", "Apache Superset", "DATA OPS", "Data visualization & BI platform", "Python / TS", "#38bdf8"),
        ("proj-submitty.svg", "02", "Submitty", "AUTOMATION", "Automated grading & submission", "PHP / Python", "#10b981"),
        ("proj-metasploit.svg", "03", "Metasploit", "SECURITY", "Exploit & security research suite", "Ruby / Sec", "#ef4444"),
        ("proj-agentreplay.svg", "04", "AgentReplay", "AI SYSTEMS", "Deterministic AI agent replay", "Python / AI", "#f59e0b"),
        ("proj-circuitverse.svg", "05", "CircuitVerse", "SIMULATION", "Digital logic circuit simulator", "Ruby / JS", "#a855f7"),
        ("proj-oppia.svg", "06", "Oppia", "OPEN SOURCE", "Interactive learning platform", "Python / TS", "#06b6d4"),
    ]
    for fname, idx, name, sector, desc, lang, accent in pods:
        with open(f"{OUT_DIR}/{fname}", "w", encoding="utf-8") as f:
            f.write(render_project_pod(idx, name, sector, desc, lang, accent))

    # 3 Clickable Tactical Comms Pills
    comms = [
        ("comms-github.svg", "GitHub HQ", "@adityasharma-wrk", "#38bdf8"),
        ("comms-repos.svg", "Deployments", "All public repositories", "#f59e0b"),
        ("comms-stars.svg", "Tracked Stars", "Starred open-source", "#10b981"),
    ]
    for fname, label, sub, accent in comms:
        with open(f"{OUT_DIR}/{fname}", "w", encoding="utf-8") as f:
            f.write(render_comms_pill(label, sub, accent))

    print(f"Generated all Defense-Tech Bento tiles in {OUT_DIR}/")


if __name__ == "__main__":
    main()
