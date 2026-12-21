"""Render the profile's activity SVGs from the last year of GitHub contributions:
a "Wrapped"-style stats card and a contribution grid patrolled by a pixel cat.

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
        "weeks": weeks,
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


ACCENT = [(0.0, (0xFF, 0x6B, 0x6B)), (0.5, (0xFE, 0xCA, 0x57)), (1.0, (0x48, 0xDB, 0xFB))]
LEVEL_ALPHA = [0, 0.4, 0.6, 0.8, 1]

# 16x11 pixel sprites. g=fur, d=stripe, w=paw/muzzle, e=eye, p=nose
RUN_BODY = [
    "...........g...g",
    "...........gg.gg",
    "...........ggggg",
    "...........gegeg",
    "g..........ggpgg",
    "g....ggdggdgwwg.",
    ".g..gggggggggg..",
    "..gggdggdggggg..",
    "....gggggggggg..",
]
RUN_LEGS_A = ["....g.g....g.g..", "....w.w....w.w.."]
RUN_LEGS_B = [".....g.g..g.g...", ".....w.w..w.w..."]
SLEEP = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "..........g..g..",
    "..........gggg..",
    "...gggggggdgdg..",
    "..ggdggdggggpgg.",
    ".gggggggggggggg.",
    ".ddddddddddddd..",
]
PIXEL_FILL = {"g": "#9aa0a6", "d": "#6e7681", "w": "#d0d7de", "e": "#48dbfb", "p": "#f4a6b7"}


def lerp_color(t: float) -> tuple[int, int, int]:
    for (t0, c0), (t1, c1) in zip(ACCENT, ACCENT[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return tuple(round(a + (b - a) * k) for a, b in zip(c0, c1))
    return ACCENT[-1][1]


def sprite(rows: list[str], px: int, y_offset: int = 0) -> str:
    out = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in PIXEL_FILL:
                out.append(
                    f'<rect x="{x * px}" y="{(y + y_offset) * px}" width="{px}" height="{px}" fill="{PIXEL_FILL[ch]}"/>'
                )
    return "".join(out)


def render_grass(login: str, s: dict) -> str:
    weeks = s["weeks"]
    cell, step, px = 11, 14, 3
    sprite_w, sprite_h = 16 * px, 11 * px
    grid_w = len(weeks) * step - (step - cell)
    W = max(800, grid_w + 60)
    x0, y0 = (W - grid_w) / 2, 84
    H = y0 + 7 * step + 50

    nonzero = sorted(d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"])
    q = [nonzero[int(len(nonzero) * f)] for f in (0.25, 0.5, 0.75)] if nonzero else [1, 1, 1]

    def level(c: int) -> int:
        if c == 0:
            return 0
        return 1 + sum(c > t for t in q)

    # Zigzag through the weeks so the walk ends on today's cell.
    last = len(weeks) - 1
    path = []
    for i, w in enumerate(weeks):
        days = sorted(w["contributionDays"], key=lambda d: d["weekday"])
        path += [(i, d) for d in (days if (last - i) % 2 == 0 else reversed(days))]

    busiest = max(path, key=lambda p: p[1]["contributionCount"])[1]["date"]
    dt, zoom_s, nap_s, start_s = 0.06, 2.2, 4.5, 0.4
    times, t = [], start_s
    for _, d in path:
        times.append(t)
        t += dt
        if d["date"] == busiest:
            zoom_at = times[-1]
            t += zoom_s
    nap_at = times[-1]
    T = nap_at + nap_s

    def pct(x: float) -> str:
        return f"{x / T * 100:.3f}%"

    def pos(i: int, d: dict) -> tuple[float, float]:
        cx = x0 + i * step + cell / 2
        cy = y0 + d["weekday"] * step + cell
        return cx - sprite_w / 2, cy - sprite_h

    cells = []
    for (i, d), ti in zip(path, times):
        x, y = x0 + i * step, y0 + d["weekday"] * step
        lv = level(d["contributionCount"])
        if lv == 0:
            cells.append(f'<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="#161b22"/>')
            continue
        r, g, b = lerp_color(i / max(last, 1))
        cells.append(
            f'<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="rgb({r},{g},{b})" '
            f'fill-opacity="{LEVEL_ALPHA[lv]}" class="cell" style="animation-delay:{ti - T:.2f}s"/>'
        )

    walk = []
    for (i, d), ti in zip(path, times):
        x, y = pos(i, d)
        walk.append(f"{pct(ti)} {{ transform: translate({x:.1f}px, {y:.1f}px); }}")
        if d["date"] == busiest:
            walk.append(f"{pct(ti + zoom_s)} {{ transform: translate({x:.1f}px, {y:.1f}px); }}")
    fx, fy = pos(*path[0])
    lx, ly = pos(*path[-1])
    walk.insert(0, f"0% {{ transform: translate({fx:.1f}px, {fy:.1f}px); }}")
    walk.append(f"100% {{ transform: translate({lx:.1f}px, {ly:.1f}px); }}")

    hop = [f"0%, {pct(zoom_at)} {{ transform: translateY(0); }}"]
    n_hops = int(zoom_s / 0.2)
    for k in range(n_hops):
        a = zoom_at + k * 0.2
        hop.append(f"{pct(a + 0.1)} {{ transform: translateY(-9px); }} {pct(a + 0.2)} {{ transform: translateY(0); }}")
    hop.append("100% { transform: translateY(0); }")

    months, seen = [], set()
    for i, w in enumerate(weeks):
        first = date.fromisoformat(w["contributionDays"][0]["date"])
        if first.day <= 7 and first.month not in seen and 0 < i < last:
            seen.add(first.month)
            months.append(f'<text x="{x0 + i * step:.1f}" y="{y0 - 30}" class="axis">{first.strftime("%b")}</text>')

    legend_x = W - 30 - 5 * step - 34
    legend = [f'<text x="{legend_x - 6}" y="{H - 22}" text-anchor="end" class="axis">Less</text>']
    for k in range(5):
        r, g, b = lerp_color(0.5)
        fill = "#161b22" if k == 0 else f"rgb({r},{g},{b})"
        legend.append(
            f'<rect x="{legend_x + k * step}" y="{H - 32}" width="{cell}" height="{cell}" rx="2" '
            f'fill="{fill}" fill-opacity="{LEVEL_ALPHA[k] or 1}"/>'
        )
    legend.append(f'<text x="{legend_x + 5 * step + 2}" y="{H - 22}" class="axis">More</text>')

    zoom_end, nap_start = pct(zoom_at + zoom_s), pct(nap_at)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="A pixel cat patrolling {s['total']:,} contributions">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
    .label {{ fill: #8b949e; font-size: 13px; font-weight: 600; letter-spacing: 2px; }}
    .axis {{ fill: #6e7681; font-size: 11px; }}
    .cell {{ transform-box: fill-box; transform-origin: center; animation: knock {T:.2f}s linear infinite; }}
    .walk {{ animation: walk {T:.2f}s linear infinite; }}
    .hop {{ animation: hop {T:.2f}s linear infinite; }}
    .awake {{ animation: awake {T:.2f}s steps(1) infinite; }}
    .asleep {{ opacity: 0; animation: asleep {T:.2f}s steps(1) infinite; }}
    .legs-a {{ animation: legs .24s steps(1) infinite; }}
    .legs-b {{ animation: legs .24s steps(1) infinite; animation-delay: -.12s; }}
    .bang {{ opacity: 0; fill: #feca57; font-size: 18px; font-weight: 800; animation: bang {T:.2f}s steps(1) infinite; }}
    .z {{ opacity: 0; fill: #8b949e; font-size: 12px; font-weight: 700; animation: z {T:.2f}s linear infinite; }}
    @keyframes knock {{ 0% {{ opacity: 1; transform: none; }} 1.2% {{ opacity: 0; transform: translateY(10px) rotate(40deg); }}
      12% {{ opacity: 0; transform: scale(0); }} 16%, 100% {{ opacity: 1; transform: scale(1); }} }}
    @keyframes walk {{ {" ".join(walk)} }}
    @keyframes hop {{ {" ".join(hop)} }}
    @keyframes awake {{ 0% {{ opacity: 1; }} {nap_start} {{ opacity: 0; }} }}
    @keyframes asleep {{ 0% {{ opacity: 0; }} {nap_start} {{ opacity: 1; }} }}
    @keyframes legs {{ 0% {{ opacity: 1; }} 50% {{ opacity: 0; }} }}
    @keyframes bang {{ 0% {{ opacity: 0; }} {pct(zoom_at)} {{ opacity: 1; }} {zoom_end} {{ opacity: 0; }} }}
    @keyframes z {{ 0%, {nap_start} {{ opacity: 0; transform: translate(0, 0); }}
      {pct(nap_at + 0.5)} {{ opacity: 1; }} 100% {{ opacity: 0; transform: translate(10px, -14px); }} }}
  </style>
  <defs>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ff6b6b"/>
      <stop offset="50%" stop-color="#feca57"/>
      <stop offset="100%" stop-color="#48dbfb"/>
    </linearGradient>
  </defs>
  <rect width="{W}" height="{H}" rx="20" fill="#0d1117"/>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="19" fill="none" stroke="url(#accent)" stroke-opacity=".6" stroke-width="2"/>
  <text x="30" y="36" class="label">🐾 CONTRIBUTION PATROL</text>
  {"".join(months)}
  {"".join(cells)}
  <text x="30" y="{H - 22}" class="axis">Grass knocked over by a cat. It grows back.</text>
  {"".join(legend)}
  <g class="walk" shape-rendering="crispEdges">
    <g class="hop">
      <text x="{sprite_w - 4}" y="-4" class="bang">!</text>
      <g class="awake">
        {sprite(RUN_BODY, px)}
        <g class="legs-a">{sprite(RUN_LEGS_A, px, 9)}</g>
        <g class="legs-b">{sprite(RUN_LEGS_B, px, 9)}</g>
      </g>
      <g class="asleep">{sprite(SLEEP, px)}</g>
      <text x="{sprite_w - 6}" y="6" class="z">z</text>
      <text x="{sprite_w + 2}" y="-2" class="z" style="animation-delay:.6s">z</text>
    </g>
  </g>
</svg>
"""


def main() -> None:
    login = os.environ.get("GITHUB_LOGIN") or sys.argv[1]
    token = os.environ["GITHUB_TOKEN"]
    stats = summarize(fetch(login, token))
    os.makedirs("assets", exist_ok=True)
    for out, svg in (("assets/wrapped.svg", render(login, stats)), ("assets/grass.svg", render_grass(login, stats))):
        with open(out, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"wrote {out}")
    print(f"{stats['total']:,} contributions")


if __name__ == "__main__":
    main()
