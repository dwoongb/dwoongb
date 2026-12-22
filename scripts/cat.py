"""Generator for assets/cat.svg. Run: python3 scripts/cat.py assets/cat.svg assets/cat.png"""
import base64
import sys

CYCLE = 17.0
W, H = 800, 320
IMG_X, IMG_Y, IMG_W, IMG_H = 14, 22, 414, 276
TERM_X, TERM_Y, TERM_W, TERM_H = 440, 34, 340, 252
TEXT_X = TERM_X + 16
LINE_Y0, LINE_H = TERM_Y + 66, 22
LINES = [
    # (start_s, type_s, svg_content)
    # The log narrates the picture: robots on the desk, Tori hunting the bug, Haru not looking up.
    (0.6, 1.2, '<tspan class="g">$</tspan> meow --spawn-agents 3'),
    (2.4, 0.9, '🤖 agent-1  fetching coffee ☕ <tspan class="g">✓</tspan>'),
    (3.6, 0.9, '🤖 agent-2  patching build 🔧 <tspan class="g">✓</tspan>'),
    (4.8, 1.0, '🤖 agent-3  bug → /dev/null ...'),
    (6.6, 1.0, '🐈 tori     <tspan class="y">⚠ bug spotted. hunting.</tspan>'),
    (8.0, 0.3, '🤖 agent-3  <tspan class="r">RUNNING</tspan>'),
    (9.4, 1.1, '🐱 haru     LGTM. didn\'t look up. 🐾'),
    (11.2, 1.4, '<tspan class="g">$</tspan> git push origin main <tspan class="c"># for treats</tspan>'),
]


def pct(t: float) -> str:
    return f"{t / CYCLE * 100:.2f}%"


css, body = [], []
for i, (start, dur, content) in enumerate(LINES):
    y = LINE_Y0 + i * LINE_H
    css.append(
        f"@keyframes l{i} {{ 0%, {pct(start)} {{ transform: scaleX(1); animation-timing-function: steps(22, end); }}"
        f" {pct(start + dur)}, 95% {{ transform: scaleX(0); }} 96%, 100% {{ transform: scaleX(1); }} }}"
    )
    body.append(f'<text x="{TEXT_X}" y="{y}" class="mono">{content}</text>')
    body.append(
        f'<rect x="{TEXT_X - 6}" y="{y - 16}" width="{TERM_W - 12}" height="22" class="cover" style="animation: l{i} {CYCLE}s infinite"/>'
    )

cursor_y = LINE_Y0 + len(LINES) * LINE_H
cursor_start = LINES[-1][0] + LINES[-1][1] + 0.3
css.append(
    f"@keyframes cur {{ 0%, {pct(cursor_start)} {{ opacity: 0; }} {pct(cursor_start + 0.01)} {{ opacity: 1; }}"
    f" 95% {{ opacity: 1; }} 96%, 100% {{ opacity: 0; }} }}"
)

with open(sys.argv[2], "rb") as f:
    img = base64.b64encode(f.read()).decode()

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Two cats, Haru and Tori, coding with tiny AI robot agents while a terminal logs the chaos">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13px; fill: #e6edf3; white-space: pre; }}
    .g {{ fill: #7ee787; }}
    .c {{ fill: #8b949e; }}
    .y {{ fill: #feca57; }}
    .r {{ fill: #ff7b72; font-weight: 700; }}
    .title {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 12px; fill: #8b949e; }}
    .cover {{ fill: #161b22; transform-box: fill-box; transform-origin: right; }}
    .cat {{ transform-box: fill-box; transform-origin: center bottom; animation: breathe 4s ease-in-out infinite; }}
    .halo {{ animation: pulse 4s ease-in-out infinite; }}
    @keyframes breathe {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.015); }} }}
    @keyframes pulse {{ 0%, 100% {{ opacity: .5; }} 50% {{ opacity: 1; }} }}
    .curline {{ animation: cur {CYCLE}s infinite; }}
    .cursor {{ fill: #e6edf3; animation: blinkc 1s steps(1) infinite; }}
    @keyframes blinkc {{ 50% {{ fill: transparent; }} }}
    {chr(10).join("    " + c for c in css)}
  </style>
  <defs>
    <radialGradient id="halo">
      <stop offset="0%" stop-color="#48dbfb" stop-opacity=".22"/>
      <stop offset="100%" stop-color="#48dbfb" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ff6b6b"/>
      <stop offset="50%" stop-color="#feca57"/>
      <stop offset="100%" stop-color="#48dbfb"/>
    </linearGradient>
  </defs>
  <rect width="{W}" height="{H}" rx="20" fill="#0d1117"/>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="19" fill="none" stroke="url(#accent)" stroke-opacity=".6" stroke-width="2"/>

  <ellipse cx="{IMG_X + IMG_W / 2}" cy="{IMG_Y + IMG_H / 2}" rx="{IMG_W / 2}" ry="{IMG_H / 2}" fill="url(#halo)" class="halo"/>
  <image href="data:image/png;base64,{img}" x="{IMG_X}" y="{IMG_Y}" width="{IMG_W}" height="{IMG_H}" class="cat"/>
  <!-- terminal -->
  <rect x="{TERM_X}" y="{TERM_Y}" width="{TERM_W}" height="{TERM_H}" rx="12" fill="#161b22" stroke="#30363d"/>
  <circle cx="{TERM_X + 20}" cy="{TERM_Y + 22}" r="5.5" fill="#ff5f56"/>
  <circle cx="{TERM_X + 38}" cy="{TERM_Y + 22}" r="5.5" fill="#ffbd2e"/>
  <circle cx="{TERM_X + 56}" cy="{TERM_Y + 22}" r="5.5" fill="#27c93f"/>
  <text x="{TERM_X + TERM_W / 2 + 24}" y="{TERM_Y + 26}" text-anchor="middle" class="title">haru@dev: ~/private-repo</text>
  <line x1="{TERM_X}" y1="{TERM_Y + 40}" x2="{TERM_X + TERM_W}" y2="{TERM_Y + 40}" stroke="#30363d"/>
  {chr(10).join("  " + b for b in body)}
  <g class="curline">
    <text x="{TEXT_X}" y="{cursor_y}" class="mono"><tspan class="g">$</tspan></text>
    <rect x="{TEXT_X + 12}" y="{cursor_y - 13}" width="8" height="16" class="cursor"/>
  </g>
</svg>
"""

with open(sys.argv[1], "w", encoding="utf-8") as f:
    f.write(svg)
print("ok")
