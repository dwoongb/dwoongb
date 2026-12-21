"""Render a "Wrapped"-style SVG card from the last year of GitHub contributions.

Reads the public contribution calendar, which includes private-repo counts
only when "Private contributions" is enabled on the profile.
"""

import json
import os
import sys
import urllib.request
from collections import Counter
from datetime import date

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
  }
}
"""

WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def fetch(login: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as res:
        body = json.load(res)
    if "errors" in body:
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]


def summarize(cc: dict) -> dict:
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    counts = [d["contributionCount"] for d in days]
    total = cal["totalContributions"]

    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)

    # Today isn't over yet, so a zero today doesn't break the streak.
    trailing = counts[:-1] if counts and counts[-1] == 0 else counts
    current = 0
    for c in reversed(trailing):
        if c == 0:
            break
        current += 1

    by_weekday = Counter()
    for d in days:
        by_weekday[d["weekday"]] += d["contributionCount"]

    busiest = max(days, key=lambda d: d["contributionCount"])
    return {
        "total": total,
        "private_pct": cc["restrictedContributionsCount"] / total * 100 if total else 0,
        "active": sum(1 for c in counts if c > 0),
        "days": len(days),
        "longest": longest,
        "current": current,
        "busiest_date": date.fromisoformat(busiest["date"]),
        "busiest_count": busiest["contributionCount"],
        "fav_weekday": WEEKDAYS[by_weekday.most_common(1)[0][0]],
        "weekend": by_weekday[0] + by_weekday[6],
        "weekly": [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks],
    }


def quips(s: dict) -> list[list[str]]:
    """Each quip is a list of lines, wrapped to fit the left column."""
    out = []
    if s["private_pct"] >= 90:
        out.append([f"{s['private_pct']:.1f}% of it lives in private repos.", "Cats don't share. 🐾"])
    elif s["private_pct"] >= 50:
        out.append([f"{s['private_pct']:.0f}% of it lives in private repos.", "Cats don't share. 🐾"])
    if s["current"] >= 7 and s["current"] == s["longest"]:
        out.append(["Currently on my longest streak ever.", "Send treats 🐟"])
    elif s["total"] and s["weekend"] / s["total"] >= 0.1:
        out.append([f"Weekends? {s['weekend']:,} contributions.", "Cats don't know what day it is."])
    else:
        out.append(["Weekends are for naps. Mostly."])
    return out


def streak_tile(s: dict) -> tuple[str, str]:
    if s["current"] and s["current"] == s["longest"]:
        return f"{s['current']}", "days and counting 🔥"
    if s["current"]:
        return f"{s['current']}", f"day streak · best {s['longest']}"
    return f"{s['longest']}", "day longest streak"


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(login: str, s: dict) -> str:
    W, H = 800, 420
    busiest = s["busiest_date"].strftime("%b %-d")
    tiles = [
        (f"{s['active']}", f"of {s['days']} days coded"),
        streak_tile(s),
        (f"{s['busiest_count']}", f"on {busiest}. Zoomies."),
        (s["fav_weekday"][:3], "busiest weekday"),
    ]

    tile_svg = []
    for i, (big, small) in enumerate(tiles):
        x = 430 + (i % 2) * 175
        y = 92 + (i // 2) * 105
        tile_svg.append(
            f'<g class="fade" style="animation-delay:{0.3 + i * 0.15:.2f}s">'
            f'<rect x="{x}" y="{y}" width="160" height="90" rx="14" class="tile"/>'
            f'<text x="{x + 16}" y="{y + 48}" class="tile-big">{esc(big)}</text>'
            f'<text x="{x + 16}" y="{y + 72}" class="tile-small">{esc(small)}</text>'
            "</g>"
        )

    weekly = s["weekly"]
    peak = max(weekly) or 1
    chart_x, chart_y, chart_w, chart_h = 40, 300, W - 80, 56
    gap = 3
    bar_w = (chart_w - gap * (len(weekly) - 1)) / len(weekly)
    bars = []
    for i, v in enumerate(weekly):
        h = max(2, v / peak * chart_h)
        x = chart_x + i * (bar_w + gap)
        bars.append(
            f'<rect x="{x:.1f}" y="{chart_y + chart_h - h:.1f}" width="{bar_w:.1f}" height="{h:.1f}" rx="2" '
            f'class="bar" style="animation-delay:{0.6 + i * 0.015:.3f}s"/>'
        )

    quip_svg, y = [], 200
    for i, lines in enumerate(quips(s)):
        for line in lines:
            quip_svg.append(
                f'<text x="40" y="{y}" class="quip fade" style="animation-delay:{0.2 + i * 0.2:.1f}s">{esc(line)}</text>'
            )
            y += 21
        y += 10
    quip_svg = "".join(quip_svg)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{s['total']:,} contributions in the last year">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
    .label {{ fill: #8b949e; font-size: 13px; font-weight: 600; letter-spacing: 2px; }}
    .handle {{ fill: #8b949e; font-size: 14px; }}
    .big {{ font-size: 76px; font-weight: 800; }}
    .unit {{ fill: #e6edf3; font-size: 20px; font-weight: 600; }}
    .quip {{ fill: #c9d1d9; font-size: 15px; }}
    .tile {{ fill: #161b22; stroke: #30363d; }}
    .tile-big {{ fill: #e6edf3; font-size: 30px; font-weight: 800; }}
    .tile-small {{ fill: #8b949e; font-size: 12.5px; }}
    .axis {{ fill: #6e7681; font-size: 11px; }}
    .bar {{ fill: url(#bars); transform-box: fill-box; transform-origin: bottom; animation: grow .5s ease-out both; }}
    .fade {{ animation: fade .6s ease-out both; }}
    @keyframes grow {{ from {{ transform: scaleY(0); }} to {{ transform: scaleY(1); }} }}
    @keyframes fade {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}
  </style>
  <defs>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ff6b6b"/>
      <stop offset="50%" stop-color="#feca57"/>
      <stop offset="100%" stop-color="#48dbfb"/>
    </linearGradient>
    <linearGradient id="bars" gradientUnits="userSpaceOnUse" x1="{chart_x}" y1="0" x2="{chart_x + chart_w}" y2="0">
      <stop offset="0%" stop-color="#ff6b6b"/>
      <stop offset="50%" stop-color="#feca57"/>
      <stop offset="100%" stop-color="#48dbfb"/>
    </linearGradient>
  </defs>
  <rect width="{W}" height="{H}" rx="20" fill="#0d1117"/>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="19" fill="none" stroke="url(#accent)" stroke-opacity=".6" stroke-width="2"/>

  <text x="40" y="52" class="label">LAST 365 DAYS · WRAPPED</text>
  <text x="{W - 40}" y="52" text-anchor="end" class="handle">@{esc(login)}</text>

  <text x="36" y="140" class="big fade" fill="url(#accent)">{s['total']:,}</text>
  <text x="40" y="168" class="unit fade" style="animation-delay:.1s">contributions</text>
  {quip_svg}

  {''.join(tile_svg)}

  {''.join(bars)}
  <text x="40" y="{chart_y + chart_h + 24}" class="axis">12 months ago</text>
  <text x="{W - 40}" y="{chart_y + chart_h + 24}" text-anchor="end" class="axis">this week</text>
</svg>
"""


def main() -> None:
    login = os.environ.get("GITHUB_LOGIN") or sys.argv[1]
    token = os.environ["GITHUB_TOKEN"]
    out = os.environ.get("OUTPUT", "assets/wrapped.svg")
    stats = summarize(fetch(login, token))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(login, stats))
    print(f"wrote {out}: {stats['total']:,} contributions")


if __name__ == "__main__":
    main()
