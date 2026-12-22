"""Render the profile's activity SVGs from the last year of GitHub contributions:
a "Wrapped"-style stats card and a contribution grid patrolled by a pixel cat.

Reads the public contribution calendar, which includes private-repo counts
only when "Private contributions" is enabled on the profile.
"""

import json
import math
import os
import random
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
        "streak_start": date.fromisoformat(days[len(trailing) - current]["date"]) if current else None,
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
        out.append([f"{s['private_pct']:.1f}% of it lives in private repos.", "Cats like their boxes closed. 🐾"])
    elif s["private_pct"] >= 50:
        out.append([f"{s['private_pct']:.0f}% of it lives in private repos.", "Cats like their boxes closed. 🐾"])
    if s["current"] >= 7 and s["current"] == s["longest"]:
        out.append([f"Longest streak ever, no naps since {s['streak_start']:%b %-d}.", "Send treats 🐟"])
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
# --- pixel cat sprites (Neva Masquerade, side view facing right) ---

SPRITE_W, SPRITE_H = 26, 20
OY = 2  # top margin so the ears fit
SPRITE_PAL = {
    "o": "#2a2230",  # outline
    "c": "#f6eee3",  # cream
    "s": "#dccbb7",  # cream shade
    "M": "#b49d8b",  # mask
    "b": "#8a7263",  # point brown
    "B": "#4d3d35",  # dark brown
    "p": "#eba7a2",  # pink
    "e": "#5aa9ff",  # eye
    "w": "#ffffff",
}


def blank():
    return [["."] * SPRITE_W for _ in range(SPRITE_H)]


def inside_ell(x, y, cx, cy, rx, ry):
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1


def seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy or 1)))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def fill(g, test, ch, only=None):
    for y in range(SPRITE_H):
        for x in range(SPRITE_W):
            if test(x, y - OY) and (only is None or g[y][x] in only):
                g[y][x] = ch


def ell(g, cx, cy, rx, ry, ch, only=None):
    fill(g, lambda x, y: inside_ell(x, y, cx, cy, rx, ry), ch, only)


def line(g, pts, r, ch, only=None):
    def test(x, y):
        px, py = x + 0.5, y + 0.5
        return any(seg_dist(px, py, *a, *b) <= r for a, b in zip(pts, pts[1:]))

    fill(g, test, ch, only)


def tri(g, a, b, c, ch):
    def s(p, q, r):
        return (p[0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[1] - r[1])

    def test(x, y):
        p = (x + 0.5, y + 0.5)
        d = (s(p, a, b), s(p, b, c), s(p, c, a))
        return not (min(d) < 0 < max(d))

    fill(g, test, ch)


def put(g, x, y, ch):
    y += OY
    if 0 <= x < SPRITE_W and 0 <= y < SPRITE_H:
        g[y][x] = ch


def outline(g):
    out = [row[:] for row in g]
    for y in range(SPRITE_H):
        for x in range(SPRITE_W):
            if g[y][x] != ".":
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < SPRITE_W and 0 <= ny < SPRITE_H and g[ny][nx] not in ".o":
                    out[y][x] = "o"
                    break
    return out


def head(g, cx, cy, ears_up=True, eyes_closed=False):
    ear_h = 0 if ears_up else 1.2
    tri(g, (cx - 3.4, cy - 1.4), (cx - 2.6, cy - 6.4 + ear_h), (cx + 0.0, cy - 2.6), "b")
    tri(g, (cx + 0.6, cy - 2.7), (cx + 3.0, cy - 6.6 + ear_h), (cx + 3.8, cy - 1.2), "b")
    tri(g, (cx - 2.8, cy - 2.2), (cx - 2.5, cy - 5.0 + ear_h), (cx - 0.9, cy - 2.8), "p")
    tri(g, (cx + 1.3, cy - 2.8), (cx + 2.8, cy - 5.2 + ear_h), (cx + 3.1, cy - 2.0), "p")
    ell(g, cx, cy, 4.3, 3.7, "c")
    ell(g, cx + 1.4, cy + 1.6, 2.6, 1.6, "c")  # muzzle
    # colorpoint mask around the eyes and nose bridge
    ell(g, cx + 0.3, cy + 0.1, 3.4, 1.7, "M", only={"c"})
    ell(g, cx + 1.9, cy + 1.2, 1.2, 1.4, "M", only={"c"})
    put(g, int(cx - 0.5), int(cy - 2.6), "b")
    put(g, int(cx + 0.5), int(cy - 2.8), "b")
    put(g, int(cx + 1.5), int(cy - 2.6), "b")
    # side view: only the near eye, small, with a dark pupil toward the front
    ex, ey = int(cx + 1.2), int(cy - 0.3)
    if eyes_closed:
        put(g, ex, ey + 1, "B")
        put(g, ex + 1, ey + 1, "B")
    else:
        put(g, ex, ey, "e")
        put(g, ex + 1, ey, "B")
    put(g, int(cx + 3.5), int(cy + 1.1), "p")  # nose
    put(g, int(cx + 2.6), int(cy + 2.4), "B")  # mouth


def run_frame(k):
    """k in 0..3: stretch, pass, gather, pass."""
    g = blank()
    bob = [0, -0.5, 0.4, -0.5][k]
    tail_tip = [(1.2, 2.2), (2.0, 1.4), (2.6, 2.6), (1.6, 1.6)][k]
    line(g, [(6.0, 9.0 + bob), (3.2, 6.6), tail_tip], 1.15, "b")
    # rings on the tail
    for t in (0.35, 0.7):
        x = 6.0 + (tail_tip[0] - 6.0) * t
        y = 9.0 + bob + (tail_tip[1] - 9.0 - bob) * t
        put(g, int(x), int(y), "B")

    fronts = [[(23.0, 15.6), (21.2, 16.2)], [(19.6, 16.4), (17.8, 16.0)], [(16.6, 16.0), (18.2, 16.4)], [(18.0, 16.0), (19.8, 16.4)]][k]
    backs = [[(3.2, 15.4), (4.8, 16.2)], [(9.0, 16.4), (7.4, 16.0)], [(11.6, 16.0), (10.0, 16.4)], [(7.6, 16.0), (9.2, 16.4)]][k]
    for i, f in enumerate(fronts):
        line(g, [(18.4, 11.0 + bob), f], 1.05, "s" if i else "c")
    for i, b in enumerate(backs):
        line(g, [(8.2, 11.0 + bob), b], 1.15, "s" if i else "c")
    for f in fronts + backs:
        put(g, int(f[0]), int(f[1]) - 0, "b")  # darker paw tips

    ell(g, 13.0, 10.0 + bob, 7.2, 3.4, "c")
    ell(g, 13.0, 8.4 + bob, 6.2, 1.3, "s", only={"c"})  # back shading
    for x in (10, 13, 16):
        put(g, x, int(7.4 + bob), "b")  # faint lynx stripes on the back
    ell(g, 18.6, 9.8 + bob, 2.8, 2.9, "c")  # chest ruff
    head(g, 20.4, 6.4 + bob)
    return outline(g)


def zoom_frame():
    """Zoomies: puffed tail straight up, legs splayed."""
    g = blank()
    line(g, [(6.2, 9.0), (4.6, 4.5), (4.4, 1.2)], 1.8, "b")
    put(g, 4, 3, "B")
    put(g, 5, 6, "B")
    for a, b in [((18.4, 11.0), (23.4, 14.6)), ((18.0, 11.0), (21.0, 16.2)), ((8.2, 11.0), (2.8, 14.4)), ((8.6, 11.0), (6.0, 16.2))]:
        line(g, [a, b], 1.05, "c")
        put(g, int(b[0]), int(b[1]), "b")
    ell(g, 13.0, 9.6, 7.2, 3.6, "c")
    ell(g, 13.0, 7.9, 6.0, 1.3, "s", only={"c"})
    ell(g, 18.6, 9.6, 2.8, 2.9, "c")
    head(g, 20.4, 6.2)
    return outline(g)


def nap_frame():
    """Curled loaf with the tail wrapped around the front."""
    g = blank()
    ell(g, 12.0, 13.0, 8.6, 3.8, "c")
    ell(g, 12.0, 11.2, 7.4, 1.6, "s", only={"c"})
    for x in (8, 11, 14):
        put(g, x, 10, "b")
    line(g, [(3.6, 14.6), (9.0, 16.4), (16.0, 16.4), (19.4, 15.4)], 1.15, "b")
    put(g, 9, 16, "B")
    put(g, 14, 16, "B")
    head(g, 18.8, 11.6, ears_up=False, eyes_closed=True)
    return outline(g)


def _sitting_body(g):
    line(g, [(8.6, 15.6), (4.6, 16.0), (2.6, 14.6), (3.2, 13.0)], 1.1, "b")
    put(g, 5, 15, "B")
    put(g, 3, 13, "B")
    ell(g, 10.8, 12.6, 5.6, 4.3, "c")  # haunch
    ell(g, 10.6, 9.6, 4.0, 1.3, "s", only={"c"})
    for x in (8, 11):
        put(g, x, 9, "b")
    line(g, [(15.4, 11.6), (15.6, 16.4)], 1.05, "s")


def sit_frame():
    g = blank()
    _sitting_body(g)
    line(g, [(17.2, 11.6), (17.4, 16.4)], 1.05, "c")
    put(g, 15, 15, "b")
    put(g, 17, 15, "b")
    ell(g, 16.0, 10.6, 3.2, 4.2, "c")  # chest
    ell(g, 17.0, 10.2, 2.4, 2.6, "c")  # ruff
    head(g, 18.0, 5.4)
    return outline(g)


def groom_frame(k):
    """Licking a raised front paw; k alternates paw-at-mouth (tongue out) and a lick stroke."""
    g = blank()
    _sitting_body(g)
    put(g, 15, 15, "b")
    ell(g, 16.0, 11.0, 3.2, 3.8, "c")
    head(g, 16.6, 6.6 + 0.4 * k, eyes_closed=True)
    # the raised leg sits in front of the cream chest, so it needs its own dark edge to read
    elbow, paw = (15.6, 13.0), (19.8, 9.6 + 1.0 * k)
    line(g, [elbow, paw], 1.75, "o")
    line(g, [elbow, paw], 0.9, "c")
    ell(g, paw[0] + 0.3, paw[1], 1.5, 1.2, "o")
    ell(g, paw[0] + 0.3, paw[1], 1.0, 0.7, "b")
    put(g, int(paw[0] + 1.3), int(paw[1] + 0.6), "p")  # toe bean
    if k == 0:
        put(g, int(paw[0] - 1.2), int(paw[1] - 0.6), "p")  # tongue
    return outline(g)


def crouch_frame(k):
    """Hunting crouch: belly low, head forward, butt wiggling (k toggles)."""
    g = blank()
    lift = [0.0, -0.8][k]
    line(g, [(6.0, 12.4 + lift), (2.6, 13.6), (1.0, 12.6 + k)], 1.1, "b")  # low tail, tip twitching
    put(g, 3, 11 + int(lift), "B")
    for a, b in [((19.0, 14.0), (23.6, 16.2)), ((17.6, 14.0), (21.4, 16.4)), ((8.4, 13.4 + lift), (6.4, 16.4)), ((9.6, 13.4 + lift), (9.0, 16.4))]:
        line(g, [a, b], 1.05, "c")
        put(g, int(b[0]), int(b[1]), "b")
    line(g, [(8.6, 11.4 + lift), (14.0, 12.4), (19.0, 13.0)], 3.0, "c")  # flattened body
    line(g, [(8.6, 10.2 + lift), (14.0, 11.0), (18.0, 11.6)], 1.0, "s", only={"c"})
    head(g, 20.6, 10.4)
    return outline(g)


TORI_PAL = {
    "o": "#2a2230",
    "c": "#b08e6b",  # tabby base
    "s": "#98785a",
    "M": "#cfb795",  # lighter muzzle and eye band
    "b": "#5c4434",
    "B": "#2f2219",
    "p": "#eba7a2",
    "e": "#7fd36b",  # green eye
    "w": "#ffffff",
    "k": "#4a3628",  # mackerel stripe
}


def tabby(g):
    """Mackerel stripes: short dark bars hanging from the spine, every third column of the body."""
    out = [row[:] for row in g]
    for x in range(1, 18, 3):
        col = [y for y in range(SPRITE_H) if g[y][x] in "cs"]
        if not col:
            continue
        for y in range(col[0], min(col[0] + 3, col[-1])):
            if g[y][x] in "cs":
                out[y][x] = "k"
    return out


BUG_PAL = {"o": "#1b1420", "g": "#5fbf4a", "G": "#d9c24a", "h": "#2a3a24"}
BUG_FRAMES = [
    [".....o.o", "..ooooo.", ".oggGgho", "oggGgghh", ".oggGgho", "..ooooo.", "..o.o.o."],
    [".....o.o", "..ooooo.", ".oggGgho", "oggGgghh", ".oggGgho", "..ooooo.", ".o.o.o.."],
]


def to_svg_rects(g, px, pal=None):
    pal = pal or SPRITE_PAL
    out = []
    for y, row in enumerate(g):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch == ".":
                x += 1
                continue
            run = 1
            while x + run < len(row) and row[x + run] == ch:
                run += 1
            out.append(f'<rect x="{x * px}" y="{y * px}" width="{run * px}" height="{px}" fill="{pal[ch]}"/>')
            x += run
    return "".join(out)


def lerp_color(t: float) -> tuple[int, int, int]:
    for (t0, c0), (t1, c1) in zip(ACCENT, ACCENT[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return tuple(round(a + (b - a) * k) for a, b in zip(c0, c1))
    return ACCENT[-1][1]


def plan_patrol(weeks: list, rng: random.Random) -> dict:
    """Random stroll that starts and ends on today's cell (so the loop is seamless),
    drifting toward busy days and stopping by the busiest one for zoomies."""
    days = {(i, d["weekday"]): d for i, w in enumerate(weeks) for d in w["contributionDays"]}
    today = max(days, key=lambda k: days[k]["date"])
    busiest = max(days, key=lambda k: days[k]["contributionCount"])
    cand = list(days)
    weight = [days[k]["contributionCount"] ** 0.5 + 0.3 for k in cand]

    def pick(cur):
        for _ in range(200):
            k = rng.choices(cand, weight)[0]
            if 6 <= abs(k[0] - cur[0]) <= 22:
                return k
        return k  # short calendars may have no cell in range

    def route(a, b, n_before, n_after):
        pts, cur = [a], a
        for _ in range(n_before):
            cur = pick(cur)
            pts.append(cur)
        pts.append(busiest)
        cur = busiest
        for _ in range(n_after):
            cur = pick(cur)
            pts.append(cur)
        pts.append(b)
        return pts

    def length(pts):
        return sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(pts, pts[1:]))

    tries = [route(today, today, rng.randint(1, 3), rng.randint(1, 3)) for _ in range(40)]
    waypoints = min(tries, key=lambda pts: abs(length(pts) - 150))

    t, cur, face = 0.0, today, 1
    keys = [(0.0, cur)]
    states, faces, visits = [], [(0.0, 1)], {}

    def stay(state, dur):
        nonlocal t
        states.append((state, t, t + dur))
        t += dur
        keys.append((t, cur))

    stay("sit", 1.0)  # waking up
    final = len(waypoints) - 2
    for n, target in enumerate(waypoints[1:]):
        gait, dt = rng.choice([("walk", 0.15), ("run", 0.07), ("run", 0.07)])
        start = t
        while cur != target:
            dx, dy = target[0] - cur[0], target[1] - cur[1]
            horiz = dx and (not dy or rng.random() < abs(dx) / (abs(dx) + abs(dy) * 1.5))
            for _ in range(rng.randint(1, 3)):
                if horiz and cur[0] != target[0]:
                    sx = 1 if target[0] > cur[0] else -1
                    if sx != face:
                        face = sx
                        faces.append((t, face))
                    cur = (cur[0] + sx, cur[1])
                elif not horiz and cur[1] != target[1]:
                    cur = (cur[0], cur[1] + (1 if target[1] > cur[1] else -1))
                else:
                    break
                t += dt
                keys.append((t, cur))
                visits.setdefault(cur, t)
        if t > start:
            states.append((gait, start, t))
        if n == final:
            break
        if target == busiest:
            stay("zoom", 2.2)
            continue
        act = rng.choice(["none", "sit", "groom", "groom"]) if n else "none"
        if act == "sit":
            dur = rng.uniform(1.4, 2.0)
            faces.append((t + dur * 0.35, -face))  # look around
            faces.append((t + dur * 0.7, face))
            stay("sit", dur)
        elif act == "groom":
            stay("groom", rng.uniform(1.8, 2.6))
    nap_at = t
    stay("nap", 4.5)
    return {"keys": keys, "states": states, "faces": faces, "visits": visits, "days": days, "T": t, "nap_at": nap_at}


def lattice_path(a, b, rng):
    """Cell-by-cell route from a to b, mixing horizontal and vertical runs so it doesn't look like an L."""
    path, cur = [a], a
    while cur != b:
        dx, dy = b[0] - cur[0], b[1] - cur[1]
        horiz = dx and (not dy or rng.random() < abs(dx) / (abs(dx) + abs(dy) * 1.5))
        for _ in range(rng.randint(1, 3)):
            if horiz and cur[0] != b[0]:
                cur = (cur[0] + (1 if dx > 0 else -1), cur[1])
            elif not horiz and cur[1] != b[1]:
                cur = (cur[0], cur[1] + (1 if dy > 0 else -1))
            else:
                break
            path.append(cur)
    return path


def plan_hunt(weeks: list, rng: random.Random) -> dict:
    """Tori stalks a bug: it runs, stops, Tori crouches and pounces. The bug escapes twice
    and gets eaten on the third pounce, back where the loop started, so the loop is seamless."""
    cols = len(weeks)
    home = (rng.randint(0, cols - 1) if cols < 10 else rng.randint(4, cols - 5), rng.randint(1, 5))
    stops = [(max(0, min(cols - 1, home[0] + rng.choice([-4, 4]))), rng.randint(0, 6))]
    for _ in range(2):
        prev = stops[-1]
        for _ in range(200):
            c = (rng.randint(0, cols - 1), rng.randint(0, 6))
            if 6 <= abs(c[0] - prev[0]) <= 14:
                break  # short calendars may have no cell in range; the last pick is used
        stops.append(c)
    stops.append(home)

    dt, leap, fade = 0.09, 0.32, 0.4
    bug, tori, crouch, leaps = [(0.0, stops[0])], [(0.0, home)], [], []
    t_bug, tori_at, t_tori = fade, home, 1.2  # Tori notices the bug a beat after it appears
    faces = [(0.0, 1 if stops[0][0] >= home[0] else -1)]
    caught = 0.0
    bug.append((fade, stops[0]))
    tori.append((t_tori, home))
    for k in range(1, len(stops)):
        route = lattice_path(stops[k - 1], stops[k], rng)
        if len(route) < 4:  # keep enough room for Tori to stop short of the bug
            route = lattice_path(stops[k - 1], (stops[k][0], (stops[k][1] + 3) % 7), rng)
            stops[k] = route[-1]
        for i, c in enumerate(route[1:], 1):
            bug.append((t_bug + i * dt, c))
        bug_arrive = t_bug + (len(route) - 1) * dt

        chase = (lattice_path(tori_at, stops[k - 1], rng) if tori_at != stops[k - 1] else [tori_at]) + route[1:-2]
        last_x = chase[0][0]
        for i, c in enumerate(chase[1:], 1):
            t = t_tori + i * dt
            if c[0] != last_x:
                faces.append((t - dt, 1 if c[0] > last_x else -1))
                last_x = c[0]
            tori.append((t, c))
        tori_arrive = t_tori + (len(chase) - 1) * dt
        ready = max(bug_arrive + 0.9, tori_arrive + 0.9)
        target = stops[k]
        if target[0] != last_x:
            faces.append((tori_arrive, 1 if target[0] > last_x else -1))
        crouch.append((tori_arrive, ready))
        tori.append((ready, chase[-1]))
        tori.append((ready + leap, target))
        leaps.append(ready)
        bug.append((ready, target))
        t_bug, tori_at, t_tori = ready, target, ready + leap
        caught = ready + leap
    T = caught + 2.2  # licks its paw after the meal
    tori.append((T, home))
    return {"bug": bug, "tori": tori, "crouch": crouch, "leaps": leaps, "faces": faces,
            "caught": caught, "T": T, "leap": leap, "fade": fade, "start": 1.2}


def render_grass(login: str, s: dict) -> str:
    weeks = s["weeks"]
    cell, step, px = 11, 14, 2
    sprite_w, sprite_h = SPRITE_W * px, SPRITE_H * px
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

    last = len(weeks) - 1
    # A new stroll every day: the card is re-rendered daily, seeded by today's date.
    plan = plan_patrol(weeks, random.Random(max(d["date"] for w in weeks for d in w["contributionDays"])))
    T, nap_at, visits = plan["T"], plan["nap_at"], plan["visits"]

    def pct(x: float) -> str:
        return f"{x / T * 100:.3f}%"

    def pos(c: tuple[int, int]) -> tuple[float, float]:
        cx = x0 + c[0] * step + cell / 2
        cy = y0 + c[1] * step + cell
        return cx - sprite_w / 2, cy - sprite_h

    cells = []
    for (i, wd), d in sorted(plan["days"].items()):
        x, y = x0 + i * step, y0 + wd * step
        lv = level(d["contributionCount"])
        if lv == 0:
            cells.append(f'<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="#161b22"/>')
            continue
        r, g, b = lerp_color(i / max(last, 1))
        anim = f' class="cell" style="animation-delay:{visits[(i, wd)] - T:.2f}s"' if (i, wd) in visits else ""
        cells.append(
            f'<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="rgb({r},{g},{b})" '
            f'fill-opacity="{LEVEL_ALPHA[lv]}"{anim}/>'
        )

    walk = []
    for t, c in plan["keys"]:
        x, y = pos(c)
        walk.append(f"{pct(t)} {{ transform: translate({x:.1f}px, {y:.1f}px); }}")
    walk.append(walk[-1].replace(pct(plan["keys"][-1][0]), "100%", 1))

    flip = f"translate({sprite_w}px, 0) scale(-1, 1)"
    face = [f"{pct(t)} {{ transform: {'translate(0px, 0) scale(1, 1)' if f > 0 else flip}; }}" for t, f in plan["faces"]]

    def toggle(names: set) -> str:
        spans = sorted((a, b) for st, a, b in plan["states"] if st in names)
        frames = ["0% { opacity: 0; }"]
        for a, b in spans:
            frames.append(f"{pct(a)} {{ opacity: 1; }} {pct(b)} {{ opacity: 0; }}")
        return " ".join(frames)

    zoom_at = next(a for st, a, b in plan["states"] if st == "zoom")
    zoom_s = 2.2
    hop = [f"0%, {pct(zoom_at)} {{ transform: translateY(0); }}"]
    for k in range(int(zoom_s / 0.2)):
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

    # Tori runs on its own clock, so its keyframes use their own percentages.
    hunt = plan_hunt(weeks, random.Random("tori" + max(d["date"] for w in weeks for d in w["contributionDays"])))
    T2 = hunt["T"]

    def pct2(x: float) -> str:
        return f"{x / T2 * 100:.3f}%"

    bug_w, bug_h = len(BUG_FRAMES[0][0]) * px, len(BUG_FRAMES[0]) * px

    def bug_pos(c):
        return x0 + c[0] * step + cell / 2 - bug_w / 2, y0 + c[1] * step + cell / 2 - bug_h / 2

    tori_walk = " ".join(f"{pct2(t)} {{ transform: translate({pos(c)[0]:.1f}px, {pos(c)[1]:.1f}px); }}" for t, c in hunt["tori"])
    bug_walk = " ".join(f"{pct2(t)} {{ transform: translate({bug_pos(c)[0]:.1f}px, {bug_pos(c)[1]:.1f}px); }}" for t, c in hunt["bug"])
    bug_walk += f" 100% {{ transform: translate({bug_pos(hunt['bug'][-1][1])[0]:.1f}px, {bug_pos(hunt['bug'][-1][1])[1]:.1f}px); }}"
    tori_face = " ".join(f"{pct2(t)} {{ transform: {'translate(0px, 0) scale(1, 1)' if f > 0 else flip}; }}" for t, f in hunt["faces"])
    tori_hop = ["0% { transform: translateY(0); }"]
    for a in hunt["leaps"]:
        tori_hop.append(f"{pct2(a)} {{ transform: translateY(0); }} {pct2(a + hunt['leap'] / 2)} {{ transform: translateY(-12px); }} "
                        f"{pct2(a + hunt['leap'])} {{ transform: translateY(0); }}")
    tori_hop.append("100% { transform: translateY(0); }")

    def toggle2(spans) -> str:
        return " ".join(["0% { opacity: 0; }"] + [f"{pct2(a)} {{ opacity: 1; }} {pct2(b)} {{ opacity: 0; }}" for a, b in spans])

    first_run = hunt["start"]
    runs, last = [], first_run
    for (a, b), lp in zip(hunt["crouch"], hunt["leaps"]):
        runs.append((last, a))
        last = lp + hunt["leap"]
    sit_spans = [(0, first_run), (hunt["caught"], T2)]
    leap_spans = [(lp, lp + hunt["leap"]) for lp in hunt["leaps"]]
    tori_run = [tabby(run_frame(k)) for k in range(4)]
    tori_frames = "".join(
        f'<g class="fr" style="animation-delay:{k * 0.09 - 0.36:.2f}s">{to_svg_rects(f, px, TORI_PAL)}</g>' for k, f in enumerate(tori_run)
    )
    tori_crouch = "".join(
        f'<g class="fc" style="animation-delay:{k * 0.25 - 0.5:.2f}s">{to_svg_rects(tabby(crouch_frame(k)), px, TORI_PAL)}</g>' for k in range(2)
    )
    tori_groom = "".join(
        f'<g class="fg" style="animation-delay:{k * 0.35 - 0.7:.2f}s">{to_svg_rects(tabby(groom_frame(k)), px, TORI_PAL)}</g>' for k in range(2)
    )
    bug_frames = "".join(
        f'<g class="fb" style="animation-delay:{k * 0.08 - 0.16:.2f}s">{to_svg_rects(f, px, BUG_PAL)}</g>' for k, f in enumerate(BUG_FRAMES)
    )
    run_rects = [to_svg_rects(run_frame(k), px) for k in range(4)]
    run_frames = "".join(f'<g class="fr" style="animation-delay:{k * 0.09 - 0.36:.2f}s">{r}</g>' for k, r in enumerate(run_rects))
    walk_frames = "".join(f'<g class="fw" style="animation-delay:{k * 0.16 - 0.64:.2f}s">{r}</g>' for k, r in enumerate(run_rects))
    groom_frames = "".join(
        f'<g class="fg" style="animation-delay:{k * 0.35 - 0.7:.2f}s">{to_svg_rects(groom_frame(k), px)}</g>' for k in range(2)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Haru, a pixel cat, patrolling {s['total']:,} contributions while Tori hunts a bug">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
    .label {{ fill: #8b949e; font-size: 13px; font-weight: 600; letter-spacing: 2px; }}
    .axis {{ fill: #6e7681; font-size: 11px; }}
    .cell {{ transform-box: fill-box; transform-origin: center; animation: knock {T:.2f}s linear infinite; }}
    .walk {{ animation: walk {T:.2f}s linear infinite; }}
    .hop {{ animation: hop {T:.2f}s linear infinite; }}
    .face {{ animation: face {T:.2f}s steps(1) infinite; }}
    .st {{ opacity: 0; animation-duration: {T:.2f}s; animation-timing-function: steps(1); animation-iteration-count: infinite; }}
    .fr {{ opacity: 0; animation: fr .36s steps(1) infinite; }}
    .fw {{ opacity: 0; animation: fr .64s steps(1) infinite; }}
    .fg {{ opacity: 0; animation: fg .7s steps(1) infinite; }}
    .bang {{ opacity: 0; fill: #feca57; font-size: 18px; font-weight: 800; animation: bang {T:.2f}s steps(1) infinite; }}
    .z {{ opacity: 0; fill: #8b949e; font-size: 12px; font-weight: 700; animation: z {T:.2f}s linear infinite; }}
    @keyframes knock {{ 0% {{ opacity: 1; transform: none; }} 1.2% {{ opacity: 0; transform: translateY(10px) rotate(40deg); }}
      12% {{ opacity: 0; transform: scale(0); }} 16%, 100% {{ opacity: 1; transform: scale(1); }} }}
    @keyframes walk {{ {" ".join(walk)} }}
    @keyframes hop {{ {" ".join(hop)} }}
    @keyframes face {{ {" ".join(face)} }}
    @keyframes s-run {{ {toggle({"run"})} }}
    @keyframes s-walk {{ {toggle({"walk"})} }}
    @keyframes s-sit {{ {toggle({"sit"})} }}
    @keyframes s-groom {{ {toggle({"groom"})} }}
    @keyframes s-zoom {{ {toggle({"zoom"})} }}
    @keyframes s-nap {{ {toggle({"nap"})} }}
    @keyframes fr {{ 0% {{ opacity: 1; }} 25% {{ opacity: 0; }} }}
    @keyframes fg {{ 0% {{ opacity: 1; }} 50% {{ opacity: 0; }} }}
    .t-walk {{ animation: t-walk {T2:.2f}s linear infinite; }}
    .t-hop {{ animation: t-hop {T2:.2f}s ease-in-out infinite; }}
    .t-face {{ animation: t-face {T2:.2f}s steps(1) infinite; }}
    .t-st {{ opacity: 0; animation-duration: {T2:.2f}s; animation-timing-function: steps(1); animation-iteration-count: infinite; }}
    .b-walk {{ animation: b-walk {T2:.2f}s linear infinite; }}
    .b-vis {{ animation: b-vis {T2:.2f}s linear infinite; }}
    .fc {{ opacity: 0; animation: fg .5s steps(1) infinite; }}
    .fb {{ opacity: 0; animation: fg .16s steps(1) infinite; }}
    @keyframes t-walk {{ {tori_walk} }}
    @keyframes t-hop {{ {" ".join(tori_hop)} }}
    @keyframes t-face {{ {tori_face} }}
    @keyframes t-run {{ {toggle2(runs)} }}
    @keyframes t-crouch {{ {toggle2(hunt["crouch"])} }}
    @keyframes t-leap {{ {toggle2(leap_spans)} }}
    @keyframes t-sit {{ {toggle2(sit_spans)} }}
    @keyframes b-walk {{ {bug_walk} }}
    @keyframes b-vis {{ 0% {{ opacity: 0; }} {pct2(hunt["fade"])} {{ opacity: 1; }} {pct2(hunt["caught"] - 0.01)} {{ opacity: 1; }} {pct2(hunt["caught"])}, 100% {{ opacity: 0; }} }}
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
  <text x="30" y="36" class="label">🐾 HARU &amp; TORI ON PATROL</text>
  {"".join(months)}
  {"".join(cells)}
  <text x="30" y="{H - 22}" class="axis">Haru knocks the grass over. It grows back.</text>
  {"".join(legend)}
  <g class="b-walk" shape-rendering="crispEdges"><g class="b-vis">{bug_frames}</g></g>
  <g class="t-walk" shape-rendering="crispEdges">
    <g class="t-hop">
      <g class="t-face">
        <g class="t-st" style="animation-name:t-run">{tori_frames}</g>
        <g class="t-st" style="animation-name:t-crouch">{tori_crouch}</g>
        <g class="t-st" style="animation-name:t-leap">{to_svg_rects(tabby(run_frame(0)), px, TORI_PAL)}</g>
        <g class="t-st" style="animation-name:t-sit">{tori_groom}</g>
      </g>
    </g>
  </g>
  <g class="walk" shape-rendering="crispEdges">
    <g class="hop">
      <text x="{sprite_w / 2 - 2}" y="2" class="bang">!</text>
      <g class="face">
        <g class="st" style="animation-name:s-run">{run_frames}</g>
        <g class="st" style="animation-name:s-walk">{walk_frames}</g>
        <g class="st" style="animation-name:s-sit">{to_svg_rects(sit_frame(), px)}</g>
        <g class="st" style="animation-name:s-groom">{groom_frames}</g>
        <g class="st" style="animation-name:s-zoom">{to_svg_rects(zoom_frame(), px)}</g>
        <g class="st" style="animation-name:s-nap">{to_svg_rects(nap_frame(), px)}</g>
      </g>
      <text x="{sprite_w - 6}" y="16" class="z">z</text>
      <text x="{sprite_w}" y="8" class="z" style="animation-delay:.6s">z</text>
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
