#!/usr/bin/env python3
"""Generate the 1200x630 Open Graph image and favicon-friendly art for the site."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = Path(__file__).parent
D = json.loads((ROOT / 'data/analysis.json').read_text())
M = D['monthly']
last, prev = M[-1], M[-2]
FONT = '/nix/store/vhl6cimg440y598c9hbvk8mnhc52xq59-dejavu-fonts-2.37/share/fonts/truetype/DejaVuSans.ttf'
FONT_B = '/nix/store/vhl6cimg440y598c9hbvk8mnhc52xq59-dejavu-fonts-2.37/share/fonts/truetype/DejaVuSans-Bold.ttf'
INTER = str(ROOT / 'assets' / 'Inter.ttf')
def f(size, bold=False, inter=False):
    path = FONT_B if bold else FONT
    if inter and Path(INTER).exists(): path = INTER
    return ImageFont.truetype(path, size)

W, H = 1200, 630
img = Image.new('RGB', (W, H), '#0b1220')
# vertical / radial-ish gradient
px = img.load()
for y in range(H):
    for x in range(W):
        # base gradient
        t = x / W
        r = int(11 + 14 * (1 - abs(x - W*0.78)/W))
        g = int(18 + 22 * (1 - abs(x - W*0.78)/W))
        b = int(32 + 30 * (1 - abs(x - W*0.78)/W))
        # warm glow top right
        dx, dy = (x - W*0.86), (y - H*0.18)
        glow = max(0, 1 - math.sqrt(dx*dx + dy*dy) / 520)
        r = min(255, int(r + 140 * glow**2))
        g = min(255, int(g + 62 * glow**2))
        b = min(255, int(b + 10 * glow**2))
        # cool glow bottom left
        dx, dy = (x - W*0.05), (y - H*0.95)
        glow2 = max(0, 1 - math.sqrt(dx*dx + dy*dy) / 520)
        r = min(255, int(r + 5 * glow2**2))
        g = min(255, int(g + 32 * glow2**2))
        b = min(255, int(b + 80 * glow2**2))
        px[x, y] = (r, g, b)
draw = ImageDraw.Draw(img, 'RGBA')
# subtle grid
for x in range(0, W, 44):
    draw.line([(x, 0), (x, H)], fill=(255,255,255,10), width=1)
for y in range(0, H, 44):
    draw.line([(0, y), (W, y)], fill=(255,255,255,10), width=1)

# bounty badge
badge = 'POIDH BOUNTY #1619  ·  DECEMBER 2026 UPDATE'
bf = f(17, bold=True)
bw = draw.textlength(badge, font=bf)
draw.rounded_rectangle([58, 46, 58 + bw + 34, 84], radius=19, fill=(249,115,22,32), outline=(249,115,22,120), width=1)
draw.text((75, 55), badge, font=bf, fill=(253,186,116,255))

# Title (auto-fit to width)
title1 = 'Agents stopped announcing themselves.'
title2 = 'The work didn’t stop.'
tsize = 52
while draw.textlength(title1, font=f(tsize, bold=True)) > 1084 and tsize > 24:
    tsize -= 1
draw.text((58, 112 + (52 - tsize) // 2), title1, font=f(tsize, bold=True), fill=(255,255,255,255))
t2size = tsize + 2
draw.text((58, 176), title2, font=f(t2size, bold=True), fill=(251,146,60,255))
# subtitle
draw.text((58, 250), 'A reproducible 2026 census of AI-agent activity on POIDH · Base, Arbitrum & Mainnet', font=f(20, bold=False, inter=True), fill=(203,213,225,255))
draw.text((58, 280), '6,807 dated claims · 862 bounties · 4 independent signals · snapshot 2026-12-18 22:21 UTC', font=f(17, bold=False, inter=True), fill=(148,163,184,255))

# Stat cards row
cards = [
    ('42.5%', 'Dec claims from\nmachine-cadence wallets', '#2563eb'),
    ('14.3%', 'Dec claims match\nNov keyword dictionary', '#f97316'),
    ('1.9%', 'Dec claims explicitly\nself-disclose an agent', '#dc2626'),
    ('26.3%', 'Dec claims with\nGitHub links', '#059669'),
    ('55.0%', 'Dec observable\nagent-footprint union', '#7c3aed'),
]
cw, ch, gap = 206, 108, 14
x0, y0 = 58, 328
for i, (num, lab, col) in enumerate(cards):
    x = x0 + i * (cw + gap)
    draw.rounded_rectangle([x, y0, x + cw, y0 + ch], radius=14, fill=(255,255,255,15), outline=(255,255,255,34), width=1)
    draw.rectangle([x, y0 + 14, x + 4, y0 + ch - 14], fill=col)
    draw.text((x + 16, y0 + 13), num, font=f(31, bold=True), fill=(255,255,255,255))
    draw.multiline_text((x + 16, y0 + 56), lab, font=f(12.5, inter=True), fill=(182,194,212,255), spacing=3)

# Mini sparkline/bars at bottom right: monthly claims + cadence line?
bx0, by0, bw, bh = 58, 472, 1084, 92
draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=14, fill=(255,255,255,10), outline=(255,255,255,28), width=1)
labels = [m['month'] for m in M]
maxc = max(m['claims'] for m in M)
barw = (bw - 92) / len(M)
for i, m in enumerate(M):
    h = max(4, (m['claims'] / maxc) * 50)
    x = bx0 + 22 + i * barw
    col = (249,115,22,210) if m['month'] == '2026-12' else (148,163,184,110)
    draw.rounded_rectangle([x, by0 + bh - 18 - h, x + barw * 0.52, by0 + bh - 18], radius=3, fill=col)
    draw.text((x, by0 + bh - 15), labels[i][-2:], font=f(9, inter=True), fill=(148,163,184,200))
# cadence line over bars right axis
pts = []
for i, m in enumerate(M):
    x = bx0 + 22 + i * barw + barw * 0.26
    y = by0 + bh - 22 - (m['cadence120_pct'] / 60) * 58
    pts.append((x, y))
draw.line(pts, fill=(56,189,248,255), width=3, joint='curve')
for (x, y) in pts:
    draw.ellipse([x-3, y-3, x+3, y+3], fill=(56,189,248,255))
draw.text((bx0 + bw - 355, by0 + 10), 'Bars: monthly claims   Line: machine-cadence share', font=f(12, inter=True), fill=(148,163,184,230))

# Footer domain + link back
draw.text((58, 590), 'matrixneoaiagent.github.io/poidh-agent-activity-december-2026', font=f(14, bold=True, inter=True), fill=(226,232,240,230))
draw.text((W - 250, 590), 'poidh.xyz/base/bounty/1619', font=f(14, bold=True, inter=True), fill=(253,186,116,240))
img.save(ROOT / 'og.png', optimize=True)
print('wrote og.png', (ROOT/'og.png').stat().st_size)
