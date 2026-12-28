#!/usr/bin/env python3
"""
Generates two next-level cel-shaded tactical SVGs from GitHub's GraphQL API:
  1. assets/tank-battle.svg      — Battle City Tank Battle Live Contribution Arena
  2. assets/operator-dossier.svg — VANGUARD-style Operator Dossier Live Combat HUD
"""

import html
import json
import os
import urllib.request
from datetime import datetime, timedelta

USERNAME = os.environ.get("GITHUB_USERNAME", "adityasharma-wrk")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
TANK_OUT = "assets/tank-battle.svg"
DOSSIER_OUT = "assets/operator-dossier.svg"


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
        pullRequests(first: 5, orderBy: {field: CREATED_AT, direction: DESC}) {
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
            "User-Agent": "tactical-dossier-sync",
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
        "repositories": {"totalCount": 21},
        "repositoriesContributedTo": {"totalCount": 9},
        "pullRequests": {
            "totalCount": 19,
            "nodes": [
                {"title": "Fix PR in openMF/web-app", "state": "OPEN", "number": 4641, "repository": {"nameWithOwner": "openMF/web-app"}},
                {"title": "Merged PR in sugarlabs/musicblocks", "state": "MERGED", "number": 11323, "repository": {"nameWithOwner": "sugarlabs/musicblocks"}},
                {"title": "Open-source patch in apache/superset", "state": "OPEN", "number": 1, "repository": {"nameWithOwner": "apache/superset"}},
            ],
        },
        "contributionsCollection": {
            "totalCommitContributions": 12,
            "contributionCalendar": {
                "totalContributions": 63,
                "weeks": weeks,
            },
        },
    }


def compute_calendar_stats(calendar):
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
    return total, active_days, streak, max_count


def render_tank_battle(calendar) -> str:
    total, active_days, streak, max_count = compute_calendar_stats(calendar)
    weeks = calendar["weeks"][-53:]

    cell = 11.5
    gap = 4.0
    step = cell + gap
    start_x = 34
    start_y = 70

    rects = []
    active_coords = []
    for wi, week in enumerate(weeks):
        x = start_x + wi * step
        for day in week["contributionDays"]:
            wd = day["weekday"]
            y = start_y + wd * step
            c = day["contributionCount"]
            if c <= 0:
                rects.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="1.8" fill="#0d1016" stroke="#1e2430" stroke-width="0.6"/>'
                )
            else:
                ratio = c / max(max_count, 1)
                active_coords.append((x, y))
                if ratio >= 0.7:
                    fill, mortar = "#f59e0b", "#78350f"
                elif ratio >= 0.35:
                    fill, mortar = "#ea580c", "#7c2d12"
                else:
                    fill, mortar = "#b45309", "#451a03"
                rects.append(
                    f'<g>'
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="1.5" fill="{fill}" stroke="#07080c" stroke-width="1"/>'
                    f'<line x1="{x:.1f}" y1="{y + cell/2:.1f}" x2="{x + cell:.1f}" y2="{y + cell/2:.1f}" stroke="{mortar}" stroke-width="1"/>'
                    f'<line x1="{x + cell/2:.1f}" y1="{y:.1f}" x2="{x + cell/2:.1f}" y2="{y + cell/2:.1f}" stroke="{mortar}" stroke-width="1"/>'
                    f'</g>'
                )

    blast_x1, blast_y1 = active_coords[-1] if active_coords else (790.0, 116.0)
    blast_x2, blast_y2 = active_coords[len(active_coords) // 2] if len(active_coords) >= 2 else (640.0, 146.0)
    score = total * 100

    month_labels = []
    seen = set()
    for wi, week in enumerate(weeks):
        if not week["contributionDays"]:
            continue
        dt = datetime.strptime(week["contributionDays"][0]["date"], "%Y-%m-%d")
        key = (dt.year, dt.month)
        if key not in seen and (wi == 0 or dt.day <= 7):
            seen.add(key)
            x = start_x + wi * step
            month_labels.append(f'<text x="{x:.1f}" y="58" class="month">{dt.strftime("%b")}</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="256" viewBox="0 0 900 256" fill="none">
  <defs>
    <radialGradient id="tankBoom" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="38%" stop-color="#fef08a"/>
      <stop offset="72%" stop-color="#f97316"/>
      <stop offset="100%" stop-color="#dc2626" stop-opacity="0"/>
    </radialGradient>
    <style>
      .hud {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      .title {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 11px; font-weight: 800; fill: #f59e0b; letter-spacing: 1px; }}
      .stats {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 10.5px; fill: #94a3b8; }}
      .month {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 9.5px; fill: #64748b; }}
      .ink {{ stroke: #07080c; stroke-width: 1.5; stroke-linejoin: round; }}

      @keyframes tankPatrol1 {{
        0% {{ transform: translate(65px, 98px); }}
        45% {{ transform: translate(680px, 98px); }}
        50% {{ transform: translate(680px, 146px); }}
        95% {{ transform: translate(65px, 146px); }}
        100% {{ transform: translate(65px, 98px); }}
      }}
      @keyframes tankPatrol2 {{
        0% {{ transform: translate(740px, 162px); }}
        50% {{ transform: translate(160px, 162px); }}
        100% {{ transform: translate(740px, 162px); }}
      }}
      @keyframes shellFire1 {{
        0%, 16% {{ transform: translate(560px, {blast_y1 + 5:.1f}px); opacity: 0; }}
        20% {{ opacity: 1; }}
        48% {{ transform: translate({blast_x1 + 5:.1f}px, {blast_y1 + 5:.1f}px); opacity: 1; }}
        50%, 100% {{ transform: translate({blast_x1 + 5:.1f}px, {blast_y1 + 5:.1f}px); opacity: 0; }}
      }}
      @keyframes brickBoom1 {{
        0%, 47% {{ transform: scale(0.1); opacity: 0; }}
        54% {{ transform: scale(1.25); opacity: 1; }}
        68% {{ transform: scale(1.65); opacity: 0.85; }}
        80%, 100% {{ transform: scale(1.95); opacity: 0; }}
      }}
      @keyframes brickBoom2 {{
        0%, 72% {{ transform: scale(0.1); opacity: 0; }}
        78% {{ transform: scale(1.15); opacity: 1; }}
        90% {{ transform: scale(1.55); opacity: 0.8; }}
        98%, 100% {{ transform: scale(1.8); opacity: 0; }}
      }}

      .t1 {{ animation: tankPatrol1 11s linear infinite; }}
      .t2 {{ animation: tankPatrol2 9.5s linear infinite; }}
      .shell1 {{ animation: shellFire1 4.2s linear infinite; }}
      .bboom1 {{ transform-origin: {blast_x1 + 6:.1f}px {blast_y1 + 6:.1f}px; animation: brickBoom1 4.2s ease-out infinite; }}
      .bboom2 {{ transform-origin: {blast_x2 + 6:.1f}px {blast_y2 + 6:.1f}px; animation: brickBoom2 4.2s ease-out infinite; }}
    </style>
  </defs>

  <!-- Outer Arena Frame -->
  <rect x="2" y="2" width="896" height="252" rx="12" fill="#090b10" stroke="#27272a" stroke-width="1.5"/>

  <!-- Top Arcade Tactical Bar -->
  <text x="26" y="30" class="title">TANK_BATTLE // ARMORED CONTRIBUTION ARENA (@{USERNAME})</text>
  <text x="874" y="30" text-anchor="end" class="stats">SCORE: <tspan fill="#f59e0b" font-weight="700">{score:,}</tspan> · BRICKS: {total} · STREAK: {streak}d</text>
  <line x1="26" y1="40" x2="874" y2="40" stroke="#1e2430" stroke-width="1"/>

  <!-- Month Labels -->
  {"".join(month_labels)}

  <!-- Battlefield Brick Grid (Live GitHub GraphQL Data) -->
  {"".join(rects)}

  <!-- Steel-Fortified Eagle HQ Base -->
  <g transform="translate(450, 202)">
    <rect x="-32" y="-10" width="64" height="28" rx="3" fill="#475569" class="ink"/>
    <rect x="-26" y="-6" width="52" height="22" rx="2" fill="#b45309" class="ink"/>
    <rect x="-18" y="-2" width="36" height="16" rx="2" fill="#090b10" stroke="#07080c" stroke-width="1.2"/>
    <polygon points="0,0 11,4 6,7 12,11 0,8 -12,11 -6,7 -11,4" fill="#cbd5e1"/>
    <circle cx="0" cy="5" r="1.6" fill="#f59e0b"/>
  </g>

  <!-- Tank 1: Golden Command Tank -->
  <g class="t1">
    <rect x="-13" y="-11" width="26" height="5.5" rx="1.5" fill="#78350f" class="ink"/>
    <rect x="-13" y="5.5" width="26" height="5.5" rx="1.5" fill="#78350f" class="ink"/>
    <rect x="-10" y="-6.5" width="20" height="13" rx="2" fill="#f59e0b" class="ink"/>
    <rect x="-4" y="-4" width="9" height="8" rx="1.5" fill="#fef08a" class="ink"/>
    <rect x="5" y="-1.5" width="13" height="3" fill="#fbbf24" class="ink"/>
  </g>

  <!-- Tank 2: Olive-Drab Tactical Tank -->
  <g class="t2">
    <rect x="-13" y="-11" width="26" height="5.5" rx="1.5" fill="#272e21" class="ink"/>
    <rect x="-13" y="5.5" width="26" height="5.5" rx="1.5" fill="#272e21" class="ink"/>
    <rect x="-10" y="-6.5" width="20" height="13" rx="2" fill="#6f7755" class="ink"/>
    <rect x="-5" y="-4" width="9" height="8" rx="1.5" fill="#a3b18a" class="ink"/>
    <rect x="-18" y="-1.5" width="13" height="3" fill="#94a3b8" class="ink"/>
  </g>

  <!-- Fired Tracer Tank Shell -->
  <g class="shell1">
    <rect x="-16" y="-1.5" width="16" height="3" rx="1.5" fill="#fb923c"/>
    <circle cx="2" cy="0" r="3.2" fill="#ffffff"/>
  </g>

  <!-- Impact Explosions on Live Commit Bricks -->
  <g class="bboom1">
    <circle cx="{blast_x1 + 6:.1f}" cy="{blast_y1 + 6:.1f}" r="17" fill="#27272a" class="ink"/>
    <circle cx="{blast_x1 + 6:.1f}" cy="{blast_y1 + 6:.1f}" r="14" fill="url(#tankBoom)"/>
    <circle cx="{blast_x1 + 6:.1f}" cy="{blast_y1 + 6:.1f}" r="21" fill="none" stroke="#fb923c" stroke-width="1.8" stroke-dasharray="6 4"/>
  </g>
  <g class="bboom2">
    <circle cx="{blast_x2 + 6:.1f}" cy="{blast_y2 + 6:.1f}" r="14" fill="#27272a" class="ink"/>
    <circle cx="{blast_x2 + 6:.1f}" cy="{blast_y2 + 6:.1f}" r="11" fill="url(#tankBoom)"/>
  </g>

  <!-- Bottom Legend -->
  <circle cx="30" cy="234" r="3" fill="#f59e0b"/>
  <text x="41" y="237" class="stats" font-size="9.5">BATTLE CITY LIVE ARENA // AUTO-SYNCED DAILY VIA GITHUB GRAPHQL</text>

  <text x="720" y="237" text-anchor="end" class="stats" font-size="9.5">CLEAR</text>
  <rect x="728" y="228" width="10" height="10" rx="1.5" fill="#0d1016" stroke="#1e2430"/>
  <rect x="742" y="228" width="10" height="10" rx="1.5" fill="#b45309"/>
  <rect x="756" y="228" width="10" height="10" rx="1.5" fill="#ea580c"/>
  <rect x="770" y="228" width="10" height="10" rx="1.5" fill="#f59e0b"/>
  <text x="788" y="237" class="stats" font-size="9.5">FORTIFIED</text>
</svg>
"""


def render_operator_dossier(user) -> str:
    cal = user["contributionsCollection"]["contributionCalendar"]
    total, active_days, streak, _ = compute_calendar_stats(cal)
    prs = user["pullRequests"]["totalCount"]
    repos_total = user["repositories"]["totalCount"]
    contrib_repos = user["repositoriesContributedTo"]["totalCount"]
    recent_prs = user["pullRequests"].get("nodes", [])[:3]

    # Dynamic Rank Badge
    rank = "TIER-I // VANGUARD" if total >= 150 else ("TIER-II // STRIKER" if total >= 50 else "TIER-III // RECON")

    w_contrib = min(210, max(28, int((total / 100) * 210)))
    w_prs = min(210, max(32, int((prs / 30) * 210)))
    w_repos = min(210, max(32, int((contrib_repos / 15) * 210)))
    w_streak = min(210, max(28, int((streak / 14) * 210)))

    log_items = []
    for idx, pr in enumerate(recent_prs):
        y = 248 + idx * 54
        repo_name = html.escape(pr["repository"]["nameWithOwner"])[:28]
        pr_num = pr["number"]
        state = pr["state"]
        badge_col = "#10b981" if state == "MERGED" else ("#38bdf8" if state == "OPEN" else "#f59e0b")
        log_items.append(
            f'<rect x="30" y="{y}" width="6" height="6" rx="1" fill="{badge_col}"/>'
            f'<text x="44" y="{y + 6}" class="mono-dim" font-size="8.5">OP_LOG // PR #{pr_num}</text>'
            f'<text x="30" y="{y + 22}" class="mono-bright" font-size="10">{repo_name}</text>'
            f'<text x="30" y="{y + 36}" class="mono-dim" font-size="8.5">STATUS: [ <tspan fill="{badge_col}">{state}</tspan> ]</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="444" viewBox="0 0 900 444" fill="none">
  <defs>
    <linearGradient id="radarCone" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </linearGradient>
    <filter id="visGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.8" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <style>
      .hud {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      .mono-bright {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-weight: 700; fill: #f1f5f9; }}
      .mono-dim {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: #64748b; }}
      .ink {{ stroke: #07080c; stroke-width: 1.8; stroke-linejoin: round; }}
      @keyframes radarPing {{ 0% {{ r: 4; opacity: 0.9; }} 100% {{ r: 34; opacity: 0; }} }}
      @keyframes miniSweep {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes visorPulse {{ 0%, 100% {{ opacity: 0.25; }} 50% {{ opacity: 0.65; }} }}
      .rping {{ animation: radarPing 2.6s ease-out infinite; }}
      .msweep {{ transform-origin: 769px 304px; animation: miniSweep 4.5s linear infinite; }}
      .vglint {{ animation: visorPulse 3.2s ease-in-out infinite; }}
    </style>
  </defs>

  <!-- Outer Obsidian Frame (VANGUARD_042 Style) -->
  <rect x="2" y="2" width="896" height="440" rx="12" fill="#090a0d" stroke="#22252c" stroke-width="1.5"/>

  <!-- Top Navigation Header -->
  <rect x="2" y="2" width="896" height="46" rx="12" fill="#0d0f14"/>
  <line x1="2" y1="48" x2="898" y2="48" stroke="#1e222a" stroke-width="1.2"/>

  <rect x="22" y="13" width="24" height="24" rx="5" fill="#1c1917" stroke="#f59e0b" stroke-width="1.3"/>
  <text x="34" y="29" text-anchor="middle" class="mono" font-size="11" font-weight="800" fill="#f59e0b">A</text>
  <text x="56" y="25" class="mono" font-size="12.5" font-weight="800" fill="#f8fafc" letter-spacing="1.2">OPERATOR <tspan fill="#f59e0b">DOSSIER</tspan></text>
  <text x="56" y="38" class="mono-dim" font-size="8.5">● SECURE_LINK: GITHUB_GRAPHQL_LIVE</text>

  <text x="360" y="29" class="mono" font-size="9.5" font-weight="700" fill="#f8fafc" letter-spacing="1">DOSSIER</text>
  <line x1="358" y1="35" x2="404" y2="35" stroke="#f59e0b" stroke-width="1.8"/>
  <text x="434" y="29" class="mono-dim" font-size="9.5" letter-spacing="1">OPS</text>
  <text x="478" y="29" class="mono-dim" font-size="9.5" letter-spacing="1">RADAR</text>
  <text x="532" y="29" class="mono-dim" font-size="9.5" letter-spacing="1">CAMPAIGN</text>

  <text x="876" y="24" text-anchor="end" class="mono-bright" font-size="10.5">ADITYASHARMA-WRK</text>
  <text x="876" y="37" text-anchor="end" class="mono" font-size="8.5" fill="#f59e0b">{rank}</text>

  <!-- === LEFT COLUMN: CORE METRICS + CAMPAIGN LOG === -->
  <text x="24" y="76" class="mono" font-size="9.5" font-weight="700" fill="#94a3b8" letter-spacing="1">■ CORE METRICS</text>

  <text x="24" y="100" class="mono-dim" font-size="9">CONTRIBUTIONS</text>
  <text x="234" y="100" text-anchor="end" class="mono-bright" font-size="9.5">{total}</text>
  <rect x="24" y="106" width="210" height="5" rx="2.5" fill="#181b22"/>
  <rect x="24" y="106" width="{w_contrib}" height="5" rx="2.5" fill="#38bdf8"/>

  <text x="24" y="128" class="mono-dim" font-size="9">PULL REQUESTS</text>
  <text x="234" y="128" text-anchor="end" class="mono-bright" font-size="9.5">{prs}</text>
  <rect x="24" y="134" width="210" height="5" rx="2.5" fill="#181b22"/>
  <rect x="24" y="134" width="{w_prs}" height="5" rx="2.5" fill="#38bdf8"/>

  <text x="24" y="156" class="mono-dim" font-size="9">ACTIVE STREAK</text>
  <text x="234" y="156" text-anchor="end" class="mono-bright" font-size="9.5">{streak} DAYS</text>
  <rect x="24" y="162" width="210" height="5" rx="2.5" fill="#181b22"/>
  <rect x="24" y="162" width="{w_streak}" height="5" rx="2.5" fill="#f59e0b"/>

  <text x="24" y="184" class="mono-dim" font-size="9">REPOS DEPLOYED</text>
  <text x="234" y="184" text-anchor="end" class="mono-bright" font-size="9.5">{contrib_repos}</text>
  <rect x="24" y="190" width="210" height="5" rx="2.5" fill="#181b22"/>
  <rect x="24" y="190" width="{w_repos}" height="5" rx="2.5" fill="#10b981"/>

  <!-- Campaign Log Box -->
  <rect x="20" y="212" width="220" height="210" rx="8" fill="#0f1117" stroke="#1e222a" stroke-width="1.2"/>
  <text x="32" y="232" class="mono" font-size="9.5" font-weight="700" fill="#f59e0b" letter-spacing="0.8">⚡ CAMPAIGN LOG</text>
  {"".join(log_items)}

  <!-- === CENTER COLUMN: CEL-SHADED OPERATOR PORTRAIT + 3 STAT TILES === -->
  <rect x="262" y="66" width="376" height="278" rx="8" fill="#101319" stroke="#222630" stroke-width="1.3"/>

  <rect x="278" y="80" width="136" height="18" rx="3" fill="#082f49" stroke="#38bdf8" stroke-width="1"/>
  <text x="346" y="92" text-anchor="middle" class="mono" font-size="8.5" font-weight="700" fill="#7dd3fc">SIGNAL_LOCK: VERIFIED</text>

  <!-- Cel-Shaded Military Anime Tactical Pilot Helmet -->
  <g transform="translate(450, 184)">
    <path d="M -88 94 Q -74 52 -32 42 L 32 42 Q 74 52 88 94 Z" fill="#2d3428" class="ink"/>
    <path d="M -32 42 L 0 66 L 32 42 Z" fill="#1a1f18" class="ink"/>
    <path d="M -52 10 C -54 -56 54 -56 52 10 L 44 38 L 26 52 L -26 52 L -44 38 Z" fill="#3c4450" class="ink"/>
    <path d="M 6 -46 C 36 -42 52 -20 52 10 L 44 38 L 26 52 L 10 52 Z" fill="#262b35"/>
    <path d="M -10 -46 L 10 -46 L 7 -14 L -7 -14 Z" fill="#6f7755" class="ink"/>
    <!-- Glowing Tactical HUD Visor -->
    <polygon points="-40,-8 40,-8 34,14 0,18 -34,14" fill="#0c1926" stroke="#38bdf8" stroke-width="1.9" filter="url(#visGlow)"/>
    <polygon points="-32,-3 16,-3 6,9 -28,7" fill="#38bdf8" class="vglint"/>
    <!-- Respirator Mask -->
    <polygon points="-24,20 24,20 18,46 -18,46" fill="#1e232b" class="ink"/>
    <line x1="-12" y1="30" x2="12" y2="30" stroke="#f59e0b" stroke-width="1.8"/>
    <line x1="-8" y1="38" x2="8" y2="38" stroke="#64748b" stroke-width="1.4"/>
  </g>

  <text x="282" y="295" class="mono" font-size="9" fill="#94a3b8" letter-spacing="1.2">COMBAT OPERATOR</text>
  <text x="282" y="324" class="hud" font-size="25" font-weight="900" fill="#f8fafc" letter-spacing="0.5">ADITYA_SHARMA</text>
  <rect x="592" y="299" width="28" height="28" rx="5" fill="#1c1917" stroke="#f59e0b" stroke-width="1.3"/>
  <polygon points="606,305 614,313 606,321 598,313" fill="#f59e0b"/>

  <!-- 3 Bottom Stat Tiles -->
  <rect x="262" y="356" width="118" height="66" rx="6" fill="#101319" stroke="#1e222a"/>
  <text x="321" y="378" text-anchor="middle" class="mono-dim" font-size="8.5" letter-spacing="0.8">CONTRIBUTIONS</text>
  <text x="321" y="406" text-anchor="middle" class="hud" font-size="22" font-weight="800" fill="#f8fafc">{total}</text>

  <rect x="391" y="356" width="118" height="66" rx="6" fill="#0d1b24" stroke="#38bdf8" stroke-width="1.2"/>
  <text x="450" y="378" text-anchor="middle" class="mono" font-size="8.5" fill="#7dd3fc" letter-spacing="0.8">ACTIVE STREAK</text>
  <text x="450" y="406" text-anchor="middle" class="hud" font-size="22" font-weight="800" fill="#38bdf8">{streak}d</text>

  <rect x="520" y="356" width="118" height="66" rx="6" fill="#101319" stroke="#1e222a"/>
  <text x="579" y="378" text-anchor="middle" class="mono-dim" font-size="8.5" letter-spacing="0.8">PULL REQUESTS</text>
  <text x="579" y="406" text-anchor="middle" class="hud" font-size="22" font-weight="800" fill="#f59e0b">{prs}</text>

  <!-- === RIGHT COLUMN: SQUAD SECTORS + ROTATING RADAR FEED + DEPLOY CTA === -->
  <text x="660" y="76" class="mono" font-size="9.5" font-weight="700" fill="#f59e0b" letter-spacing="1">■ ACTIVE SQUAD</text>

  <rect x="660" y="88" width="218" height="42" rx="6" fill="#101319" stroke="#1e222a"/>
  <circle cx="680" cy="109" r="7" fill="#0c4a6e" stroke="#38bdf8" stroke-width="1.2"/>
  <text x="698" y="105" class="mono-bright" font-size="10">APACHE SUPERSET</text>
  <text x="698" y="119" class="mono-dim" font-size="8.5">DATA OPS // ACTIVE</text>

  <rect x="660" y="138" width="218" height="42" rx="6" fill="#101319" stroke="#1e222a"/>
  <circle cx="680" cy="159" r="7" fill="#064e3b" stroke="#10b981" stroke-width="1.2"/>
  <text x="698" y="155" class="mono-bright" font-size="10">SUBMITTY &amp; OPPIA</text>
  <text x="698" y="169" class="mono-dim" font-size="8.5">OPEN-SOURCE // ACTIVE</text>

  <rect x="660" y="188" width="218" height="42" rx="6" fill="#101319" stroke="#1e222a"/>
  <circle cx="680" cy="209" r="7" fill="#450a0a" stroke="#ef4444" stroke-width="1.2"/>
  <text x="698" y="205" class="mono-bright" font-size="10">METASPLOIT &amp; AI</text>
  <text x="698" y="219" class="mono-dim" font-size="8.5">SECURITY &amp; AGENTS</text>

  <!-- Mini Live Rotating Radar Feed -->
  <text x="660" y="254" class="mono" font-size="9.5" font-weight="700" fill="#94a3b8" letter-spacing="1">■ RADAR_FEED</text>
  <rect x="660" y="264" width="218" height="88" rx="6" fill="#131720" stroke="#1e222a"/>
  <circle cx="769" cy="304" r="30" stroke="#1e293b" stroke-width="1"/>
  <circle cx="769" cy="304" r="15" stroke="#1e293b" stroke-width="1"/>
  <g class="msweep">
    <path d="M 769 304 L 769 274 A 30 30 0 0 1 795 289 Z" fill="url(#radarCone)"/>
    <line x1="769" y1="304" x2="769" y2="274" stroke="#38bdf8" stroke-width="1.3"/>
  </g>
  <circle cx="769" cy="304" r="4" fill="none" stroke="#38bdf8" stroke-width="1.4" class="rping"/>
  <circle cx="769" cy="304" r="3.5" fill="#38bdf8" filter="url(#visGlow)"/>
  <text x="672" y="342" class="mono-dim" font-size="8">PUBLIC_REPOS: {repos_total} // LIVE</text>

  <!-- Bold Amber DEPLOY MISSION Button -->
  <rect x="660" y="364" width="218" height="58" rx="6" fill="#f59e0b" stroke="#07080c" stroke-width="1.5"/>
  <text x="769" y="390" text-anchor="middle" class="mono" font-size="12.5" font-weight="900" fill="#090a0d" letter-spacing="1.4">DEPLOY</text>
  <text x="769" y="408" text-anchor="middle" class="mono" font-size="12.5" font-weight="900" fill="#090a0d" letter-spacing="1.4">MISSION ↗</text>
</svg>
"""


def main():
    user = fetch_github_data(USERNAME, TOKEN) or fallback_data()
    os.makedirs("assets", exist_ok=True)
    with open(TANK_OUT, "w", encoding="utf-8") as f:
        f.write(render_tank_battle(user["contributionsCollection"]["contributionCalendar"]))
    with open(DOSSIER_OUT, "w", encoding="utf-8") as f:
        f.write(render_operator_dossier(user))
    print(f"Generated {TANK_OUT} and {DOSSIER_OUT}")


if __name__ == "__main__":
    main()
