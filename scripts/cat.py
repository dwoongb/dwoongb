"""Generator for assets/cat.svg. Run: python3 scripts/cat.py assets/cat.svg"""
import sys

CYCLE = 14.0
LINES = [
    # (start_s, type_s, svg_content)
    (0.6, 1.2, '<tspan class="g">$</tspan> meow --spawn-agents 3'),
    (2.4, 0.9, '🤖 agent-1  writing tests ........ <tspan class="g">✓</tspan>'),
    (3.6, 0.9, '🤖 agent-2  refactoring .......... <tspan class="g">✓</tspan>'),
    (4.8, 0.9, '🤖 agent-3  fixing agent-2\'s bug  <tspan class="g">✓</tspan>'),
    (6.4, 1.1, '🐱 cat      reviewed. approved. 🐾'),
    (8.2, 1.4, '<tspan class="g">$</tspan> git push origin main <tspan class="c"># for treats</tspan>'),
]


def pct(t: float) -> str:
    return f"{t / CYCLE * 100:.2f}%"


css, body = [], []
for i, (start, dur, content) in enumerate(LINES):
    y = 104 + i * 24
    css.append(
        f"@keyframes l{i} {{ 0%, {pct(start)} {{ transform: scaleX(1); animation-timing-function: steps(22, end); }}"
        f" {pct(start + dur)}, 95% {{ transform: scaleX(0); }} 96%, 100% {{ transform: scaleX(1); }} }}"
    )
    body.append(f'<text x="372" y="{y}" class="mono">{content}</text>')
    body.append(
        f'<rect x="366" y="{y - 16}" width="392" height="22" class="cover" style="animation: l{i} {CYCLE}s infinite"/>'
    )

cursor_y = 104 + len(LINES) * 24
cursor_start = LINES[-1][0] + LINES[-1][1] + 0.3
css.append(
    f"@keyframes cur {{ 0%, {pct(cursor_start)} {{ opacity: 0; }} {pct(cursor_start + 0.01)} {{ opacity: 1; }}"
    f" 95% {{ opacity: 1; }} 96%, 100% {{ opacity: 0; }} }}"
)

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 300" width="800" height="300" role="img" aria-label="A cat in glasses coding on a laptop while directing AI agents in a terminal">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13.5px; fill: #e6edf3; white-space: pre; }}
    .g {{ fill: #7ee787; }}
    .c {{ fill: #8b949e; }}
    .title {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 12px; fill: #8b949e; }}
    .cover {{ fill: #161b22; transform-box: fill-box; transform-origin: right; }}
    .fur {{ fill: #9aa0a6; }}
    .stripe {{ fill: none; stroke: #6e7681; stroke-width: 4; stroke-linecap: round; }}
    .tail {{ fill: none; stroke: #9aa0a6; stroke-width: 14; stroke-linecap: round; transform-box: fill-box; transform-origin: left bottom; animation: swish 2.6s ease-in-out infinite alternate; }}
    .eyes {{ transform-box: fill-box; transform-origin: center; animation: blink 4.5s infinite; }}
    .ear-r {{ transform-box: fill-box; transform-origin: center bottom; animation: twitch 6s infinite; }}
    .paw {{ fill: #b1b7bd; stroke: #6e7681; stroke-width: 1.5; animation: tap .28s ease-in-out infinite alternate; }}
    .paw.r {{ animation-delay: .14s; }}
    .glow {{ fill: #48dbfb; animation: flicker 3s ease-in-out infinite; }}
    .steam {{ fill: none; stroke: #8b949e; stroke-width: 2; stroke-linecap: round; opacity: 0; animation: steam 3s ease-out infinite; }}
    .steam.b {{ animation-delay: 1.5s; }}
    .curline {{ animation: cur {CYCLE}s infinite; }}
    .cursor {{ fill: #e6edf3; animation: blinkc 1s steps(1) infinite; }}
    @keyframes swish {{ from {{ transform: rotate(-12deg); }} to {{ transform: rotate(14deg); }} }}
    @keyframes blink {{ 0%, 92%, 100% {{ transform: scaleY(1); }} 95% {{ transform: scaleY(.1); }} }}
    @keyframes twitch {{ 0%, 86%, 92%, 100% {{ transform: rotate(0); }} 88%, 94% {{ transform: rotate(12deg); }} }}
    @keyframes tap {{ from {{ transform: translateY(0); }} to {{ transform: translateY(-5px); }} }}
    @keyframes flicker {{ 0%, 100% {{ opacity: .07; }} 50% {{ opacity: .14; }} }}
    @keyframes steam {{ 0% {{ opacity: 0; transform: translateY(4px); }} 40% {{ opacity: .6; }} 100% {{ opacity: 0; transform: translateY(-12px); }} }}
    @keyframes blinkc {{ 50% {{ fill: transparent; }} }}
    {chr(10).join("    " + c for c in css)}
  </style>
  <defs>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ff6b6b"/>
      <stop offset="50%" stop-color="#feca57"/>
      <stop offset="100%" stop-color="#48dbfb"/>
    </linearGradient>
  </defs>
  <rect width="800" height="300" rx="20" fill="#0d1117"/>
  <rect x="1" y="1" width="798" height="298" rx="19" fill="none" stroke="url(#accent)" stroke-opacity=".6" stroke-width="2"/>

  <!-- desk -->
  <line x1="40" y1="252" x2="325" y2="252" stroke="#30363d" stroke-width="3" stroke-linecap="round"/>

  <!-- mug -->
  <path class="steam" d="M292 206 q-5 -7 0 -14 q5 -7 0 -14"/>
  <path class="steam b" d="M302 206 q-5 -7 0 -14 q5 -7 0 -14"/>
  <rect x="284" y="214" width="28" height="36" rx="4" fill="#30363d"/>
  <path d="M312 222 q12 0 12 10 q0 10 -12 10" fill="none" stroke="#30363d" stroke-width="5"/>

  <!-- cat -->
  <path class="tail" d="M215 238 C 255 236, 268 205, 250 180 C 242 168, 252 158, 262 166"/>
  <ellipse cx="165" cy="208" rx="62" ry="44" class="fur"/>
  <path class="stripe" d="M120 200 q8 -6 14 0 M196 200 q8 -6 14 0"/>

  <polygon points="122,110 128,66 160,94" class="fur"/>
  <polygon points="130,104 133,80 150,96" fill="#f4a6b7"/>
  <g class="ear-r">
    <polygon points="208,110 202,66 170,94" class="fur"/>
    <polygon points="200,104 197,80 180,96" fill="#f4a6b7"/>
  </g>
  <circle cx="165" cy="136" r="50" class="fur"/>
  <path class="stripe" d="M165 92 v14 M150 95 l3 11 M180 95 l-3 11"/>

  <g class="eyes">
    <ellipse cx="146" cy="134" rx="7" ry="9" fill="#7ee787"/>
    <ellipse cx="184" cy="134" rx="7" ry="9" fill="#7ee787"/>
    <ellipse cx="146" cy="135" rx="2.5" ry="7" fill="#0d1117"/>
    <ellipse cx="184" cy="135" rx="2.5" ry="7" fill="#0d1117"/>
  </g>
  <g fill="none" stroke="#e6edf3" stroke-width="2.5">
    <circle cx="146" cy="134" r="14"/>
    <circle cx="184" cy="134" r="14"/>
    <path d="M160 133 q5 -4 10 0"/>
  </g>
  <path d="M160 150 h10 l-5 6 z" fill="#f4a6b7"/>
  <path d="M157 160 q4 4 8 0 q4 4 8 0" fill="none" stroke="#3d444d" stroke-width="2" stroke-linecap="round"/>
  <g stroke="#e6edf3" stroke-width="1.5" stroke-linecap="round" opacity=".7">
    <path d="M140 154 l-30 -4 M140 159 l-30 3"/>
    <path d="M190 154 l30 -4 M190 159 l30 3"/>
  </g>
  <ellipse cx="165" cy="140" rx="44" ry="26" class="glow"/>

  <!-- laptop (back of lid faces us) -->
  <rect x="104" y="166" width="122" height="78" rx="7" fill="#d0d7de"/>
  <g fill="#8b949e">
    <ellipse cx="165" cy="210" rx="9" ry="7"/>
    <circle cx="153" cy="197" r="3.5"/>
    <circle cx="161" cy="192" r="3.5"/>
    <circle cx="169" cy="192" r="3.5"/>
    <circle cx="177" cy="197" r="3.5"/>
  </g>
  <rect x="92" y="243" width="146" height="9" rx="3" fill="#afb8c1"/>
  <ellipse cx="96" cy="240" rx="13" ry="8" class="paw"/>
  <ellipse cx="234" cy="240" rx="13" ry="8" class="paw r"/>

  <!-- terminal -->
  <rect x="350" y="36" width="414" height="228" rx="12" fill="#161b22" stroke="#30363d"/>
  <circle cx="372" cy="58" r="5.5" fill="#ff5f56"/>
  <circle cx="390" cy="58" r="5.5" fill="#ffbd2e"/>
  <circle cx="408" cy="58" r="5.5" fill="#27c93f"/>
  <text x="557" y="62" text-anchor="middle" class="title">cat@dev: ~/private-repo</text>
  <line x1="350" y1="76" x2="764" y2="76" stroke="#30363d"/>
  {chr(10).join("  " + b for b in body)}
  <g class="curline">
    <text x="372" y="{cursor_y}" class="mono"><tspan class="g">$</tspan></text>
    <rect x="384" y="{cursor_y - 13}" width="8" height="16" class="cursor"/>
  </g>
</svg>
"""

with open(sys.argv[1], "w", encoding="utf-8") as f:
    f.write(svg)
print("ok")
