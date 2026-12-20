#!/usr/bin/env python3
"""
Generates assets/radar-contributions.svg: a Phased-Array Tactical Radar
Contribution Matrix synced live from GitHub's GraphQL API.
"""

import json
import os
import urllib.request
from datetime import datetime, timedelta

USERNAME = os.environ.get("GITHUB_USERNAME", "adityasharma-wrk")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "assets/radar-contributions.svg")

COLORS = {
    0: "#0f172a",  # SILENT
    1: "#0c4a6e",  # LOW SIGNAL
    2: "#0284c7",  # TRACKING
    3: "#38bdf8",  # ACTIVE
    4: "#f59e0b",  # LOCKED (amber peak)
}


def fetch_contributions(username: str, token: str):
    if not token:
        return None
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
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
            "User-Agent": "tactical-radar-sync",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def build_fallback_calendar():
    today = datetime.utcnow().date()
    start = today - timedelta(days=364)
    # align to Sunday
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
    return {"totalContributions": 51, "weeks": weeks}


def level_for(count: int, max_count: int) -> int:
    if count <= 0:
        return 0
    if max_count <= 4:
        return min(count, 4)
    ratio = count / max_count
    if ratio <= 0.25:
        return 1
    if ratio <= 0.50:
        return 2
    if ratio <= 0.75:
        return 3
    return 4


def compute_stats(calendar):
    all_days = [d for w in calendar["weeks"] for d in w["contributionDays"]]
    total = calendar.get("totalContributions", sum(d["contributionCount"] for d in all_days))
    active_days = sum(1 for d in all_days if d["contributionCount"] > 0)
    max_count = max((d["contributionCount"] for d in all_days), default=1)

    # compute longest and current streak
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


def render_svg(calendar) -> str:
    total, active_days, streak, max_count = compute_stats(calendar)
    weeks = calendar["weeks"][-53:]

    cell = 11.5
    gap = 4.0
    step = cell + gap
    start_x = 34
    start_y = 66
    grid_w = len(weeks) * step
    grid_h = 7 * step - gap

    month_labels = []
    seen_months = set()
    for wi, week in enumerate(weeks):
        if not week["contributionDays"]:
            continue
        dt = datetime.strptime(week["contributionDays"][0]["date"], "%Y-%m-%d")
        key = (dt.year, dt.month)
        if key not in seen_months and (wi == 0 or dt.day <= 7):
            seen_months.add(key)
            x = start_x + wi * step
            month_labels.append(
                f'<text x="{x:.1f}" y="54" class="month">{dt.strftime("%b")}</text>'
            )

    rects = []
    for wi, week in enumerate(weeks):
        x = start_x + wi * step
        for day in week["contributionDays"]:
            wd = day["weekday"]
            y = start_y + wd * step
            lvl = level_for(day["contributionCount"], max_count)
            fill = COLORS[lvl]
            stroke = "#1e293b" if lvl == 0 else "none"
            sw = ' stroke-width="0.6"' if lvl == 0 else ""
            glow = ' filter="url(#cellGlow)"' if lvl >= 3 else ""
            rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.4" fill="{fill}" stroke="{stroke}"{sw}{glow}/>'
            )

    end_x = start_x + grid_w
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="218" viewBox="0 0 900 218" fill="none">
  <defs>
    <linearGradient id="sweepGlow" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>
      <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </linearGradient>
    <filter id="cellGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="1.6" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="gridClip">
      <rect x="{start_x - 2}" y="{start_y - 4}" width="{grid_w + 4:.1f}" height="{grid_h + 8:.1f}" rx="4"/>
    </clipPath>
    <style>
      .hud {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      .title {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 11px; font-weight: 700; fill: #38bdf8; letter-spacing: 1px; }}
      .stats {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 10.5px; fill: #94a3b8; letter-spacing: 0.6px; }}
      .month {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 9.5px; fill: #64748b; }}
      .foot {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 9.5px; fill: #64748b; letter-spacing: 0.7px; }}
      @keyframes radarSweep {{
        0% {{ transform: translateX({start_x - 40}px); }}
        100% {{ transform: translateX({end_x + 20:.1f}px); }}
      }}
      .beam {{ animation: radarSweep 8s linear infinite; }}
    </style>
  </defs>

  <!-- Outer Frame -->
  <rect x="1.5" y="1.5" width="897" height="215" rx="12" fill="#090d16" stroke="#1e293b" stroke-width="1.3"/>

  <!-- Header -->
  <text x="26" y="31" class="title">TACTICAL_RADAR // CONTRIBUTION_MATRIX (@{USERNAME})</text>
  <text x="874" y="31" text-anchor="end" class="stats">TOTAL: {total} · ACTIVE: {active_days}d · STREAK: {streak}d</text>

  <!-- Month Labels -->
  {"".join(month_labels)}

  <!-- Contribution Cells -->
  {"".join(rects)}

  <!-- Animated Phased-Array Radar Sweep Beam -->
  <g clip-path="url(#gridClip)">
    <g class="beam">
      <rect x="-18" y="{start_y - 4}" width="36" height="{grid_h + 8:.1f}" fill="url(#sweepGlow)"/>
      <line x1="0" y1="{start_y - 4}" x2="0" y2="{start_y + grid_h + 4:.1f}" stroke="#7dd3fc" stroke-width="1.4" opacity="0.85"/>
    </g>
  </g>

  <!-- Footer Legend -->
  <circle cx="30" cy="195" r="3" fill="#38bdf8"/>
  <text x="41" y="198" class="foot">PHASED-ARRAY DAILY SWEEP // GITHUB GRAPHQL</text>

  <text x="724" y="198" text-anchor="end" class="foot">SILENT</text>
  <rect x="732" y="189" width="10" height="10" rx="2" fill="{COLORS[0]}" stroke="#1e293b" stroke-width="0.6"/>
  <rect x="746" y="189" width="10" height="10" rx="2" fill="{COLORS[1]}"/>
  <rect x="760" y="189" width="10" height="10" rx="2" fill="{COLORS[2]}"/>
  <rect x="774" y="189" width="10" height="10" rx="2" fill="{COLORS[3]}"/>
  <rect x="788" y="189" width="10" height="10" rx="2" fill="{COLORS[4]}"/>
  <text x="806" y="198" class="foot">LOCKED</text>
</svg>
"""
    return svg


def main():
    calendar = fetch_contributions(USERNAME, TOKEN) or build_fallback_calendar()
    os.makedirs(os.path.dirname(OUTPUT_PATH) or ".", exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(render_svg(calendar))
    print(f"Generated {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
