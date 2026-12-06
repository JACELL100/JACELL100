#!/usr/bin/env python3
"""Builds the hand-drawn animated SVGs in assets/ used by the profile README.

    python .github/scripts/build_assets.py

Pure SVG + CSS/SMIL animation (no JS, no external fonts) so GitHub renders it.
"""
import math
import os
import random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets")
os.makedirs(OUT, exist_ok=True)

C = math.cos(math.pi / 6)
BG, PANEL, BAR, LINE = "#0D1117", "#0F1620", "#0A0F16", "#1F2A37"
CY, VI, GR, GOLD, RED = "#00E5FF", "#A855F7", "#14F195", "#FFC857", "#FF5F56"
TX, DIM = "#E6EDF3", "#8B949E"
FONT = "'JetBrains Mono','Fira Code','SF Mono',Consolas,'Liberation Mono',Menlo,monospace"
rnd = random.Random(8)

GLOW = ('<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
        '<feGaussianBlur stdDeviation="2.5" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')

BASE_CSS = """
.flow{stroke-dasharray:4 6;animation:flow 1s linear infinite}
@keyframes flow{to{stroke-dashoffset:-10}}
.blink{animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.cur{animation:cur 1.1s steps(1) infinite}
@keyframes cur{50%{fill-opacity:0}}
.fade{opacity:0;animation:fade .6s ease forwards}
@keyframes fade{to{opacity:1}}
.pulse{fill-opacity:.12;animation:pulse 5s ease-in-out infinite}
@keyframes pulse{0%,30%,100%{fill-opacity:.12}12%{fill-opacity:.95}}
"""


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def doc(w, h, body, css="", defs="", frame=True):
    clip = f'<clipPath id="frame"><rect width="{w}" height="{h}" rx="14"/></clipPath>'
    fr = (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{BG}" stroke="{LINE}"/>'
          if frame else "")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}">\n<style>{BASE_CSS}{css}</style>\n<defs>{GLOW}{clip}{defs}</defs>\n'
            f'{fr}\n<g clip-path="url(#frame)">\n{body}\n</g>\n</svg>\n')


def save(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print(f"wrote assets/{name} ({len(content) // 1024} KB)")


def T(x, y, s, size=12, fill=TX, weight=400, anchor="start", extra="", raw=False):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{s if raw else esc(s)}</text>')


def ts(s, fill, weight=None, cls=None):
    w = f' font-weight="{weight}"' if weight else ""
    c = f' class="{cls}"' if cls else ""
    return f'<tspan fill="{fill}"{w}{c}>{esc(s)}</tspan>'


def hexs(n):
    return "".join(rnd.choice("0123456789abcdef") for _ in range(n))


# ── isometric helpers ────────────────────────────────────────────────────────
def P(ox, oy, x, y, z):
    return (ox + (x - y) * C, oy + (x + y) * 0.5 - z)


def poly(points, fill, stroke="none", sw=1.0, extra=""):
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return (f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
            f'stroke-linejoin="round" {extra}/>')


def shade(hexc, k):
    """Mix colour toward the background; k=1 keeps the colour, k=0 is background."""
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    base = (13, 17, 23)
    return "#%02x%02x%02x" % tuple(int(bc + (c - bc) * k) for c, bc in zip((r, g, b), base))


def box(ox, oy, a, b, h, col, k=(0.35, 0.2, 0.12), sw=1.3, stroke=None):
    top = [P(ox, oy, 0, 0, h), P(ox, oy, a, 0, h), P(ox, oy, a, b, h), P(ox, oy, 0, b, h)]
    left = [P(ox, oy, 0, b, h), P(ox, oy, a, b, h), P(ox, oy, a, b, 0), P(ox, oy, 0, b, 0)]
    right = [P(ox, oy, a, 0, h), P(ox, oy, a, b, h), P(ox, oy, a, b, 0), P(ox, oy, a, 0, 0)]
    st = stroke or col
    return (poly(left, shade(col, k[1]), st, sw) + poly(right, shade(col, k[2]), st, sw)
            + poly(top, shade(col, k[0]), st, sw))


def cube(cx, cy, L, col, delay=None):
    """Iso cube whose bounding box is centred on (cx, cy)."""
    s = box(cx, cy, L, L, L, col)
    i = L * 0.22
    rh = [P(cx, cy, i, i, L), P(cx, cy, L - i, i, L), P(cx, cy, L - i, L - i, L), P(cx, cy, i, L - i, L)]
    if delay is not None:
        s += poly(rh, col, col, 1, f'class="pulse" style="animation-delay:{delay}s" filter="url(#glow)"')
    return s


def pill(x, y, s, col, size=11, h=22):
    w = len(s) * (size * 0.6 + 1) + 20
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="{col}" '
            f'fill-opacity="0.10" stroke="{col}" stroke-opacity="0.55"/>'
            + T(x + w / 2, y + h / 2 + size * 0.36, s, size, col, 700, "middle", 'letter-spacing="1"')), w


def pills(x, y, items, col, size=11, gap=8):
    out = ""
    for s in items:
        p, w = pill(x, y, s, col, size)
        out += p
        x += w + gap
    return out


def bg_grid(w, h, glow=True):
    defs = (f'<pattern id="iso" width="34.64" height="20" patternUnits="userSpaceOnUse">'
            f'<path d="M0 0 L34.64 20 M34.64 0 L0 20" stroke="#16202C" stroke-width="1"/></pattern>'
            f'<radialGradient id="fadeR"><stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            f'<mask id="gm"><rect width="{w}" height="{h}" fill="url(#fadeR)"/></mask>'
            f'<radialGradient id="bc"><stop offset="0" stop-color="{CY}" stop-opacity=".16"/>'
            f'<stop offset="1" stop-color="{CY}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="bv"><stop offset="0" stop-color="{VI}" stop-opacity=".18"/>'
            f'<stop offset="1" stop-color="{VI}" stop-opacity="0"/></radialGradient>')
    body = f'<rect width="{w}" height="{h}" fill="url(#iso)" mask="url(#gm)"/>'
    if glow:
        body += (f'<ellipse cx="{w * .2:.0f}" cy="{h * .3:.0f}" rx="{w * .35:.0f}" ry="{h * .45:.0f}" fill="url(#bv)"/>'
                 f'<ellipse cx="{w * .8:.0f}" cy="{h * .7:.0f}" rx="{w * .35:.0f}" ry="{h * .45:.0f}" fill="url(#bc)"/>')
    return defs, body


def term_bar(w, title):
    return (f'<rect width="{w}" height="36" fill="{BAR}"/><line x1="0" y1="36" x2="{w}" y2="36" stroke="{LINE}"/>'
            f'<circle cx="22" cy="18" r="6" fill="#FF5F56"/><circle cx="42" cy="18" r="6" fill="#FFBD2E"/>'
            f'<circle cx="62" cy="18" r="6" fill="#27C93F"/>' + T(w / 2, 23, title, 12, DIM, 400, "middle"))


# ── hero ─────────────────────────────────────────────────────────────────────
def hero():
    W, H, L = 1000, 560, 84
    blocks = [("#000", "GENESIS", "JACELL", "JAMBLE", VI),
              ("#001", "FULL-STACK", "DJANGO", "NEXT.JS", CY),
              ("#002", "L1 CORE", "RUST", "SOLIDITY", CY),
              ("#003", "AI / ML", "LLM·RAG", "PYTORCH", CY),
              ("#004", "GAME DEV", "UNITY", "UNREAL", CY)]
    n = len(blocks)
    cw, gap = 2 * C * L, 45
    total = n * cw + (n - 1) * gap
    x0, step, oy = (W - total) / 2 + cw / 2, cw + gap, 340
    css = """
.g1{animation:g1 4s infinite}.g2{animation:g2 4s infinite}
@keyframes g1{0%,86%,100%{transform:translate(0,0)}88%{transform:translate(-5px,1px)}90%{transform:translate(4px,-1px)}92%{transform:translate(-2px,0)}}
@keyframes g2{0%,86%,100%{transform:translate(0,0)}88%{transform:translate(5px,-1px)}90%{transform:translate(-4px,1px)}92%{transform:translate(2px,0)}}
.sweep{animation:sweep 7s linear infinite}
@keyframes sweep{from{transform:translateX(-220px)}to{transform:translateX(1200px)}}
"""
    defs, body = bg_grid(W, H)
    defs += (f'<linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="{CY}" stop-opacity="0"/>'
             f'<stop offset=".5" stop-color="{CY}" stop-opacity=".09"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></linearGradient>')
    body += term_bar(W, "jacell@xdevs-chain: ~/validator — node")

    # typed command
    cmd = [("jacell@xdevs", GR), (":~$ ", DIM), ("xdevs-node start --validator=jacell --network=github", TX)]
    nchar = sum(len(s) for s, _ in cmd)
    vals = ";".join(f"{i * 8.4:.1f}" for i in range(nchar)) + ";760"
    defs += (f'<clipPath id="type"><rect x="36" y="58" height="28" width="0">'
             f'<animate attributeName="width" values="{vals}" dur="2.2s" fill="freeze" calcMode="discrete"/>'
             f'</rect></clipPath>')
    line = "".join(ts(s, c) for s, c in cmd) + ts(" ▋", CY, cls="cur")
    body += f'<g clip-path="url(#type)">{T(40, 78, line, 14, raw=True)}</g>'
    body += (f'<g class="fade" style="animation-delay:2.4s">'
             + T(40, 102, ts("[ok] ", GR, 700) + ts("genesis loaded · validator online · peers: xDEVS, Arham Fintech, Google", DIM), 12, raw=True)
             + '</g>')

    # glitch name
    name = 'font-size="56" font-weight="800" letter-spacing="4"'
    body += (f'<text class="g1" x="40" y="170" fill="{CY}" fill-opacity=".75" {name}>JACELL JAMBLE</text>'
             f'<text class="g2" x="40" y="170" fill="{VI}" fill-opacity=".75" {name}>JACELL JAMBLE</text>'
             f'<text x="40" y="170" fill="{TX}" {name}>JACELL JAMBLE</text>')
    body += T(40, 208, "full-stack · blockchain core · ai/ml · game dev", 16, CY, 600)
    body += T(40, 234, "// founder @ xDEVS · building from mumbai, IN", 13, DIM)

    # node status panel
    px, py = 650, 56
    body += f'<rect x="{px}" y="{py}" width="310" height="180" rx="10" fill="{PANEL}" fill-opacity=".85" stroke="{LINE}"/>'
    body += f'<circle class="blink" cx="{px + 18}" cy="{py + 21}" r="4" fill="{GR}"/>'
    body += T(px + 30, py + 25, "NODE STATUS", 11, DIM, 700, extra='letter-spacing="2"')
    body += T(px + 294, py + 25, "online", 11, GR, 400, "end")
    body += f'<line x1="{px}" y1="{py + 36}" x2="{px + 310}" y2="{py + 36}" stroke="{LINE}"/>'
    rows = [("FOUNDER", "xDEVS · 7 clients shipped"), ("SDE", "Arham Fintech"),
            ("GOOGLE", "Student Ambassador"), ("TEDx", "Curator @ TEDxCRCE"), ("STAKE", "8+ hackathon wins")]
    for i, (k, v) in enumerate(rows):
        y = py + 60 + i * 24
        body += (f'<g class="fade" style="animation-delay:{0.3 + i * 0.15:.2f}s">'
                 + T(px + 18, y, k, 11, VI, 700) + T(px + 110, y, v, 12, TX) + '</g>')

    # chain links + packets
    ly = oy + 0.25 * L
    for k in range(n - 1):
        x1 = x0 + k * step + 0.5 * L * C
        x2 = x0 + (k + 1) * step - 0.5 * L * C
        mid = (x1 + x2) / 2
        body += f'<line class="flow" x1="{x1:.1f}" y1="{ly:.1f}" x2="{x2:.1f}" y2="{ly:.1f}" stroke="{CY}" stroke-opacity=".6" stroke-width="1.5"/>'
        body += (f'<rect x="{mid - 24:.1f}" y="{ly - 6:.1f}" width="26" height="12" rx="6" fill="none" stroke="{VI}" stroke-width="2.2"/>'
                 f'<rect x="{mid - 2:.1f}" y="{ly - 2:.1f}" width="26" height="4" rx="2" fill="{VI}"/>')
        body += (f'<circle r="3.2" fill="{CY}" filter="url(#glow)"><animateMotion dur="1.4s" repeatCount="indefinite" '
                 f'begin="{k * 0.35:.2f}s" path="M{x1:.1f},{ly:.1f} L{x2:.1f},{ly:.1f}"/></circle>')

    body += f'<rect class="sweep" x="0" y="250" width="200" height="200" fill="url(#sw)"/>'

    # blocks
    for i, (num, cat, r1, r2, col) in enumerate(blocks):
        cx = x0 + i * step
        body += cube(cx, oy, L, col, delay=i)
        lx, lyy = P(cx, oy, 0, L, 0)
        body += (f'<g transform="matrix({C:.4f},0.5,0,1,{lx:.1f},{lyy:.1f})">'
                 + T(L / 2, -L * 0.55, num, 15, col, 800, "middle")
                 + T(L / 2, -L * 0.3, cat, 9.5, TX, 700, "middle", 'letter-spacing="1"') + '</g>')
        rx, ry = P(cx, oy, L, L, 0)
        body += (f'<g transform="matrix({C:.4f},-0.5,0,1,{rx:.1f},{ry:.1f})">'
                 + T(L / 2, -L * 0.58, r1, 12.5, TX, 800, "middle")
                 + T(L / 2, -L * 0.36, r2, 10, col, 700, "middle") + '</g>')
        body += T(cx, oy + L + 28, f"0x{hexs(4)}…{hexs(4)}", 11, DIM, 400, "middle")
        body += T(cx, oy + L + 46, "✓ finalized", 10, GR, 400, "middle")

    # status bar
    sy = 534
    body += f'<line x1="0" y1="500" x2="{W}" y2="500" stroke="{LINE}"/>'
    body += f'<circle class="blink" cx="44" cy="{sy - 4}" r="4" fill="{GR}"/>' + T(56, sy, "SYNCED", 12, GR, 700)
    for x, k, v, c in [(160, "chain ", "github/JACELL100", TX), (410, "consensus ", "PoS · BFT", TX),
                       (610, "wins ", "8+", CY), (720, "latest ", "YC hackathon ★", GOLD)]:
        body += T(x, sy, ts(k, DIM) + ts(v, c, 700), 12, raw=True)
    save("hero.svg", doc(W, H, body, css, defs))


# ── section header ───────────────────────────────────────────────────────────
def section(i, title, note):
    W, H = 1000, 60
    css = ".run{stroke-dasharray:60 1000;animation:run 4s linear infinite}@keyframes run{from{stroke-dashoffset:60}to{stroke-dashoffset:-1000}}"
    tx = 70
    note_x = tx + len(title) * (20 * 0.6 + 3) + 18
    end = note_x + len(note) * 7.2 + 18
    body = (T(4, 37, f"0x{i:02d}", 13, VI, 800) + T(tx, 38, title, 20, CY, 800, extra='letter-spacing="3"')
            + T(note_x, 37, note, 12, DIM)
            + f'<line x1="{end:.0f}" y1="32" x2="996" y2="32" stroke="{LINE}" stroke-width="1.5"/>'
            + f'<line class="run" pathLength="1000" x1="{end:.0f}" y1="32" x2="996" y2="32" stroke="{CY}" stroke-width="2" filter="url(#glow)"/>'
            + f'<rect x="990" y="28" width="8" height="8" fill="{VI}" transform="rotate(45 994 32)"/>')
    save(f"sec-{i:02d}.svg", doc(W, H, body, css, frame=False))


# ── hall of wins (block explorer) ────────────────────────────────────────────
def wins():
    W, H = 1000, 420
    rows = [("#008", "Mochatrade × Y Combinator Hackathon", "risk engine for leveraged trading · 2026", "★ WINNER", GOLD, "1,100+ teams", "✓ FINALIZED"),
            ("#007", "Meta × Hugging Face × PyTorch — OpenEnv", "agentic RL environments", "◆ FINALIST", VI, "global", "✓ FINALIZED"),
            ("#006", "CodeStorm 2025 · Florida International Univ.", "2 track wins + 2 special awards", "★ WINNER", GOLD, "1,000+ teams", "✓ FINALIZED"),
            ("#005", "IES Hackathon 4.0", "winning team · Team40", "★ WINNER", GOLD, "500+ teams", "✓ FINALIZED"),
            ("#00x", "+ 5 more hackathon wins", "and still mining…", "★ WINNER ×5", GOLD, "—", "✓ CONFIRMED")]
    css = ".row{opacity:0;animation:rin .7s ease forwards}@keyframes rin{from{opacity:0;transform:translateX(-14px)}to{opacity:1;transform:none}}"
    defs, body = bg_grid(W, H, glow=False)
    body += f'<rect width="{W}" height="48" fill="{BAR}"/><line x1="0" y1="48" x2="{W}" y2="48" stroke="{LINE}"/>'
    body += T(24, 30, ts("⛓ EXPLORER ", CY, 800) + ts(" /  hall_of_wins  /  latest blocks", DIM), 13, raw=True)
    body += (f'<rect x="900" y="13" width="76" height="22" rx="11" fill="{GR}" fill-opacity=".1" stroke="{GR}" stroke-opacity=".6"/>'
             f'<circle class="blink" cx="916" cy="24" r="4" fill="{GR}"/>' + T(948, 28, "LIVE", 11, GR, 800, "middle", 'letter-spacing="2"'))
    for x, h in [(28, "BLOCK"), (130, "EVENT"), (590, "RESULT"), (740, "SCALE"), (860, "STATUS")]:
        body += T(x, 76, h, 10, DIM, 700, extra='letter-spacing="2"')
    body += f'<line x1="20" y1="90" x2="980" y2="90" stroke="{LINE}"/>'
    for i, (blk, title, sub, res, col, scale, st) in enumerate(rows):
        ry = 92 + i * 58
        g = f'<g class="row" style="animation-delay:{0.25 + i * 0.18:.2f}s">'
        if i == 0:
            g += f'<rect x="20" y="{ry}" width="960" height="56" fill="{GOLD}" fill-opacity=".05"/><rect x="20" y="{ry}" width="3" height="56" fill="{GOLD}"/>'
        g += T(30, ry + 25, blk, 13, VI, 800) + T(30, ry + 43, "0x" + hexs(6), 10, DIM)
        g += T(130, ry + 25, title, 14, TX, 700) + T(130, ry + 43, sub, 11, DIM)
        p, _ = pill(590, ry + 15, res, col, 11)
        g += p + T(740, ry + 31, scale, 12, TX) + T(860, ry + 31, st, 11, GR, 700)
        g += f'<line x1="20" y1="{ry + 57}" x2="980" y2="{ry + 57}" stroke="{LINE}" stroke-opacity=".6"/></g>'
        body += g
    body += T(28, 404, ts("total_wins ", DIM) + ts("8+", CY, 800) + ts("   ·   finalist ", DIM)
              + ts("Meta × HF × PyTorch", VI, 700) + ts("   ·   featured in ", DIM) + ts("Loksatta", GOLD, 700), 11, raw=True)
    save("wins.svg", doc(W, H, body, css, defs))


# ── project cards ────────────────────────────────────────────────────────────
def card_head(w, idx, ribbon, rcol, title, tagline):
    s = T(24, 40, f"▣ BUILD · {idx:02d}", 11, VI, 800, extra='letter-spacing="2"')
    if ribbon:
        rw = len(ribbon) * 7 + 20
        p, _ = pill(w - 24 - rw, 24, ribbon, rcol, 10)
        s += p
    return s + T(24, 82, title, 28, TX, 800, extra='letter-spacing="2"') + T(24, 106, tagline, 13, CY, 600)


def xdevs_card():
    W, H = 1000, 320
    defs, body = bg_grid(W, H)
    body += T(36, 44, "▣ FEATURED BUILD · 01", 11, VI, 800, extra='letter-spacing="2"')
    body += T(36, 88, "xDEVS CHAIN", 36, TX, 800, extra='letter-spacing="3"')
    body += T(36, 116, "EVM-compatible Proof-of-Stake L1 — written from scratch in Rust", 14, CY, 600)
    bullets = ["multi-validator BFT consensus, tested as a local network",
               "atomic per-block writes on redb · incremental state root",
               "JSON-RPC + WebSocket API · Prometheus metrics",
               "CI on x86_64 + ARM64 · Solidity contracts · TypeScript SDK"]
    for i, b in enumerate(bullets):
        body += T(36, 152 + i * 24, ts("› ", CY, 800) + ts(b, TX), 13, raw=True)
    body += pills(36, 254, ["RUST", "SOLIDITY", "TYPESCRIPT", "FOUNDRY", "REDB"], CY, 10)
    body += T(36, 300, "github.com/JACELL100/xdevs-chain  ·  xdevschain.tech ↗", 11, DIM)

    nodes = [(800, 80), (910, 162), (800, 244), (690, 162)]
    pairs = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)]
    for j, (a, b) in enumerate(pairs):
        (xa, ya), (xb, yb) = nodes[a], nodes[b]
        body += f'<line class="flow" x1="{xa}" y1="{ya}" x2="{xb}" y2="{yb}" stroke="{CY}" stroke-opacity=".35" stroke-width="1.2"/>'
        for d, (p, q) in enumerate([((xa, ya), (xb, yb)), ((xb, yb), (xa, ya))]):
            body += (f'<circle r="2.6" fill="{VI if d else CY}" filter="url(#glow)"><animateMotion dur="1.8s" repeatCount="indefinite" '
                     f'begin="{(j * 0.3 + d * 0.9):.2f}s" path="M{p[0]},{p[1]} L{q[0]},{q[1]}"/></circle>')
    for i, (x, y) in enumerate(nodes):
        col = VI if i == 0 else CY
        body += cube(x, y, 26, col, delay=i * 1.25)
        body += T(x, y + 44, "proposer" if i == 0 else f"validator {i}", 10, col if i == 0 else DIM, 600, "middle")
    body += T(800, 160, "BFT", 15, CY, 800, "middle", 'letter-spacing="3"')
    body += f'<g class="blink" style="animation-duration:2.4s">' + T(800, 178, "finality ✓", 10, GR, 600, "middle") + '</g>'
    save("proj-xdevs-chain.svg", doc(W, H, body, "", defs))


def mocha_card():
    W, H = 490, 312
    css = (".draw{stroke-dasharray:1000;stroke-dashoffset:1000;animation:draw 5s ease-in-out infinite}"
           "@keyframes draw{0%{stroke-dashoffset:1000}55%,90%{stroke-dashoffset:0;opacity:1}100%{stroke-dashoffset:0;opacity:0}}")
    defs, body = bg_grid(W, H)
    body += card_head(W, 2, "★ YC HACKATHON WINNER", GOLD, "MOCHAGUARD", "risk engine for leveraged trading")
    body += f'<rect x="24" y="122" width="442" height="88" rx="8" fill="{PANEL}" stroke="{LINE}"/>'
    r = random.Random(3)
    y, pts = 160.0, []
    for i in range(36):
        y = max(134, min(184, y + r.uniform(-7, 7)))
        pts.append((36 + i * 10.5, y))
    p = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    body += f'<line x1="36" y1="196" x2="400" y2="196" stroke="{RED}" stroke-dasharray="4 4" stroke-opacity=".7"/>'
    body += T(398, 192, "liq. threshold", 9, RED, 400, "end")
    body += f'<polyline class="draw" pathLength="1000" points="{p}" fill="none" stroke="{CY}" stroke-width="2" filter="url(#glow)"/>'
    lx, ly = pts[-1]
    body += f'<circle class="blink" cx="{lx:.1f}" cy="{ly:.1f}" r="4" fill="{GR}"/>'
    body += T(416, 150, "lev", 9, DIM) + T(416, 164, "5.0x", 12, TX, 700) + T(416, 184, "risk", 9, DIM) + T(416, 198, "LOW ✓", 11, GR, 700)
    body += T(24, 236, ts("› ", CY, 800) + ts("margin + leverage checks on live market data", TX), 12, raw=True)
    body += T(24, 256, ts("› ", CY, 800) + ts("LLM explanations · Merkle roots on Sepolia", TX), 12, raw=True)
    body += pills(24, 274, ["NEXT.JS", "FASTAPI", "ML", "SOLIDITY"], CY, 10)
    save("proj-mochaguard.svg", doc(W, H, body, css, defs))


def bharat_card():
    W, H = 490, 312
    css = (".feed{opacity:0;animation:feed 6s ease infinite}"
           "@keyframes feed{0%{opacity:0}8%,80%{opacity:1}92%,100%{opacity:0}}")
    defs, body = bg_grid(W, H)
    defs += (f'<linearGradient id="rad" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{GR}" stop-opacity="0"/>'
             f'<stop offset="1" stop-color="{GR}" stop-opacity=".55"/></linearGradient>')
    body += card_head(W, 3, "FEATURED IN LOKSATTA", VI, "BHARATSECURE", "AI incident reporting & response")
    body += f'<rect x="24" y="122" width="442" height="88" rx="8" fill="{PANEL}" stroke="{LINE}"/>'
    cx, cy, rr = 72, 166, 36
    for k in (1, .66, .33):
        body += f'<circle cx="{cx}" cy="{cy}" r="{rr * k:.1f}" fill="none" stroke="{GR}" stroke-opacity=".3"/>'
    body += (f'<line x1="{cx - rr}" y1="{cy}" x2="{cx + rr}" y2="{cy}" stroke="{GR}" stroke-opacity=".2"/>'
             f'<line x1="{cx}" y1="{cy - rr}" x2="{cx}" y2="{cy + rr}" stroke="{GR}" stroke-opacity=".2"/>')
    body += (f'<path d="M{cx},{cy} L{cx + rr},{cy} A{rr},{rr} 0 0,0 {cx + rr * math.cos(math.radians(50)):.1f},{cy - rr * math.sin(math.radians(50)):.1f} Z" fill="url(#rad)">'
             f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="3s" repeatCount="indefinite"/></path>')
    for j, (bx, by) in enumerate([(cx + 14, cy - 18), (cx - 20, cy + 10), (cx + 22, cy + 16)]):
        body += f'<circle class="blink" style="animation-delay:{j * .4:.1f}s" cx="{bx}" cy="{by}" r="3" fill="{RED if j == 0 else GOLD}"/>'
    feed = [("[cv]  ", "pothole detected · severity high"), ("[geo] ", "live location attached"),
            ("[llm] ", "routed → municipal desk")]
    for j, (tag, msg) in enumerate(feed):
        body += (f'<g class="feed" style="animation-delay:{j * .6:.1f}s">'
                 + T(130, 148 + j * 22, ts(tag, GR, 700) + ts(msg, TX), 11, raw=True) + '</g>')
    body += T(24, 236, ts("› ", CY, 800) + ts("photo / video reports with live location", TX), 12, raw=True)
    body += T(24, 256, ts("› ", CY, 800) + ts("CV triage · interactive maps · LLM assistant", TX), 12, raw=True)
    body += pills(24, 274, ["DJANGO", "REACT", "OPENCV", "LLM"], CY, 10)
    save("proj-bharatsecure.svg", doc(W, H, body, css, defs))


# ── tech stack as an exploded layer stack ────────────────────────────────────
def stack():
    W, H = 1000, 520
    layers = [  # bottom → top
        ("L0", "CONSENSUS", ["Rust", "Solidity", "Ethereum", "Solana", "Foundry"]),
        ("L1", "RUNTIME", ["Python", "TypeScript", "JavaScript", "Java", "C", "C++"]),
        ("L2", "DATA + CLOUD", ["PostgreSQL", "MongoDB", "Supabase", "Firebase", "AWS", "Azure", "Docker"]),
        ("L3", "SERVICES", ["Django", "DRF", "FastAPI", "Node", "Express"]),
        ("L4", "INTELLIGENCE", ["LLMs", "RAG", "PyTorch", "OpenCV", "Hugging Face", "RL"]),
        ("L5", "INTERFACE + GAMES", ["React", "Next.js", "Tailwind", "Flutter", "Unity", "Unreal"]),
    ]
    a, t, sp, ox, oy = 150, 14, 48, 190, 340
    css = ""
    for i in range(len(layers)):
        css += f".s{i}{{animation:b{i} 6s ease-in-out infinite}}@keyframes b{i}{{50%{{transform:translateY(-{i * 3}px)}}}}"
    defs, body = bg_grid(W, H)
    body += T(30, 34, ts("$ ", GR, 700) + ts("cat /proc/jacell/stack --layers", TX) + ts(" ▋", CY, cls="cur"), 13, raw=True)
    n = len(layers)
    for i, (lid, name, items) in enumerate(layers):
        f = i / (n - 1)
        c1, c2 = (168, 85, 247), (0, 229, 255)
        col = "#%02x%02x%02x" % tuple(int(x + (y - x) * f) for x, y in zip(c1, c2))
        z = i * sp
        g = f'<g class="s{i}">' + box(ox, oy - z, a, a, t, col, (0.3, 0.45, 0.3), 1.2)
        if i == n - 1:
            tx, ty = P(ox, oy - z, 0, 0, t)
            g += (f'<g transform="matrix({C:.4f},0.5,{-C:.4f},0.5,{tx:.1f},{ty:.1f})">'
                  + T(75, 82, "JACELL://STACK", 15, CY, 800, "middle", 'letter-spacing="2"') + '</g>')
        rx, ry = P(ox, oy - z, a, 0, t / 2)
        g += (f'<line x1="{rx:.1f}" y1="{ry:.1f}" x2="440" y2="{ry:.1f}" stroke="{col}" stroke-opacity=".5" stroke-dasharray="2 4"/>'
              f'<circle cx="440" cy="{ry:.1f}" r="3.5" fill="{col}" filter="url(#glow)"/>')
        g += T(456, ry - 6, ts(lid + " ", col, 800) + ts("· " + name, DIM, 700), 11, raw=True, extra='letter-spacing="2"')
        g += pills(456, ry + 2, [s.upper() for s in items], col, 10, 6)
        body += g + '</g>'
    save("stack.svg", doc(W, H, body, css, defs))


# ── buttons + footer ─────────────────────────────────────────────────────────
def button(name, label, col):
    w, h = len(label) * 8 + 64, 44
    body = (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="9" fill="{PANEL}" stroke="{col}" stroke-opacity=".7"/>'
            f'<rect x="1" y="1" width="4" height="{h - 2}" rx="2" fill="{col}"/>'
            + T(22, 27, ts("› ", col, 800) + ts(label, TX, 700) + ts("  ↗", col), 13, raw=True, extra='letter-spacing="1"'))
    save(f"btn-{name}.svg", doc(w, h, body, frame=False))


def footer():
    W, H = 1000, 150
    defs, body = bg_grid(W, H, glow=False)
    body += T(30, 42, ts("$ ", GR, 700) + ts("echo $OPEN_TO", TX), 13, raw=True)
    body += T(30, 68, "blockchain infra · full-stack roles · hackathon teams · xDEVS builds", 13, CY, 600)
    n, L = 34, 11
    stepx = (W - 60) / (n - 1)
    for i in range(n):
        x = 30 + i * stepx
        if i:
            body += f'<line x1="{x - stepx + L * C:.1f}" y1="118" x2="{x - L * C:.1f}" y2="118" stroke="{CY}" stroke-opacity=".35"/>'
        body += cube(x, 114, L, VI if i == 0 else CY, delay=round(i * 5 / n, 2))
    body += T(W - 30, 42, "EOF — thanks for syncing ⛓", 11, DIM, 400, "end")
    save("footer.svg", doc(W, H, body, "", defs))


if __name__ == "__main__":
    hero()
    for i, (t, note) in enumerate([("HALL_OF_WINS", "// 8+ blocks mined"),
                                   ("FEATURED_BUILDS", "// shipped to mainnet"),
                                   ("TECH_STACK", "// full node, every layer"),
                                   ("CONTRIBUTION_LEDGER", "// rebuilt every 12h")], 1):
        section(i, t, note)
    wins()
    xdevs_card()
    mocha_card()
    bharat_card()
    stack()
    for name, label, col in [("portfolio", "jacell.tech", CY), ("xdevs", "xdevs.in", VI),
                             ("linkedin", "LinkedIn", CY), ("email", "Email", VI), ("instagram", "Instagram", CY)]:
        button(name, label, col)
    footer()
