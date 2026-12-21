"""Generator for assets/cat.svg. Run: python3 scripts/cat.py assets/cat.svg assets/cat.png"""
import base64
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

with open(sys.argv[2], "rb") as f:
    img = base64.b64encode(f.read()).decode()

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 300" width="800" height="300" role="img" aria-label="A tabby cat in glasses coding on a laptop while directing AI agents in a terminal">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13.5px; fill: #e6edf3; white-space: pre; }}
    .g {{ fill: #7ee787; }}
    .c {{ fill: #8b949e; }}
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
  <rect width="800" height="300" rx="20" fill="#0d1117"/>
  <rect x="1" y="1" width="798" height="298" rx="19" fill="none" stroke="url(#accent)" stroke-opacity=".6" stroke-width="2"/>

  <ellipse cx="170" cy="170" rx="150" ry="120" fill="url(#halo)" class="halo"/>
  <image href="data:image/png;base64,{img}" x="34" y="16" width="272" height="272" class="cat"/>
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
