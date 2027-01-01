#!/usr/bin/env python3
"""Draws banner.svg and support.svg for the README. Usage: docs/pictures.py

Change ROWS after a change in what works where, and the text for `support.svg` in the README with it."""
import math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 8
BLACK, RED, LIGHT, GREY, DARK = "#0a0a0a", "#dc1f3a", "#ededed", "#a2a2a2", "#2a2a2a"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, 'DejaVu Sans Mono', monospace"
# Each letter fills a place 100 high: how wide it is, its filled shape, and the lines in it, 18 wide.
LETTERS = {
    "A": (48, "M0 100L14 0H34L48 100H30L28 82H20L18 100ZM21.500 66H26.500L24 32Z", ""),
    "N": (48, "M0 0H17L31 50V0H48V100H32L17 47V100H0Z", ""),
    "G": (46, "", "M37 36V22Q37 9 23 9Q9 9 9 22V78Q9 91 23 91Q37 91 37 78V57H24"),
    "I": (18, "M0 0H18V100H0Z", ""),
    "O": (46, "", "M23 9Q37 9 37 22V78Q37 91 23 91Q9 91 9 78V22Q9 9 23 9Z"),
    "R": (47, "M0 0H18V100H0Z", "M9 9H24Q37 9 37 21V38Q37 50 24 50H9M22 50Q37 50 37 63V100"),
    "M": (64, "M0 0H23L32 56L41 0H64V100H47V36L37 100H27L17 36V100H0Z", ""),
}
# How dark a dot has to be to stay away, going round every 4 dots.
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

def text(x, y, s, size=20, fill=LIGHT, weight=400, anchor="start", space=0.6):
    """Its width is set, so that all else fits with any font."""
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}" textLength="{len(s) * size * space:.1f}" lengthAdjust="spacingAndGlyphs" xml:space="preserve">{s}</text>'

def stamp(x, y, s, size=20):
    w = len(s) * size * 0.6
    return f'<rect x="{x}" y="{y - size * 1.02:.1f}" width="{w + 14:.1f}" height="{size * 1.4:.1f}" rx="2" fill="{RED}" filter="url(#rough)"/>' + text(x + 7, y, s, size, BLACK, 700)

def word(x, y, s, high):
    out, k = [], high / 100
    for c in s:
        w, solid, lines = LETTERS[c]
        out.append(f'<g transform="translate({x:.1f} {y}) scale({k})">' + (f'<path d="{solid}" fill-rule="evenodd"/>' if solid else "") + (f'<path d="{lines}" fill="none" stroke="{RED}" stroke-width="18"/>' if lines else "") + "</g>")
        x += (w + 5) * k
    return f'<g fill="{RED}" filter="url(#rough)">' + "".join(out) + "</g>", x

def vessels():
    """The branches, as points with how thick they are there."""
    random.seed(SEED); all = []
    def grow(x, y, a, w, deep):
        if w < 1.3 or deep > 7: return
        n, bend = int(random.uniform(16, 27) * (0.65 + w / 14)), random.uniform(-0.016, 0.016)
        for i in range(n):
            a += bend + random.uniform(-0.05, 0.05); x += math.cos(a) * 3; y += math.sin(a) * 3
            all.append((x, y, w * (1 - 0.18 * i / n), deep))
        s = random.uniform(0.32, 0.62)
        grow(x, y, a + s * random.uniform(0.5, 0.9), w * random.uniform(0.68, 0.8), deep + 1)
        grow(x, y, a - s * random.uniform(0.7, 1.2), w * random.uniform(0.55, 0.74), deep + 1)
    grow(1290, 205, math.pi + 0.02, 15, 0); grow(1290, 372, math.pi + 0.3, 7, 3)
    return all

def dots(points, left, wide, high, cell=2.5):
    """Vessels in red, and a grey shine around them, both of dots that are there or not."""
    nx, ny = int(wide / cell), int(high / cell)
    red = [[0.0] * nx for _ in range(ny)]; grey = [[0.0] * nx for _ in range(ny)]
    for x, y, w, deep in points:
        r, far = w / 2, w * 2.4 + 9
        for j in range(max(0, int((y - far) / cell)), min(ny, int((y + far) / cell) + 1)):
            for i in range(max(0, int((x - left - far) / cell)), min(nx, int((x - left + far) / cell) + 1)):
                d = math.hypot(left + (i + 0.5) * cell - x, (j + 0.5) * cell - y)
                if d <= r + 1.1: red[j][i] = max(red[j][i], min(1, 1.12 - 0.42 * d / (r + 1.1)) * (1 if w > 2.4 else 0.55 + w * 0.17))
                elif d < far: grey[j][i] = max(grey[j][i], 0.34 * (1 - (d - r) / (far - r)) ** 1.5)
    def path(field, fade):
        out = []
        for j in range(ny):
            i = 0
            while i < nx:
                on = lambda i: field[j][i] * min(1, max(0, (i / nx - fade) * 3.4)) > (BAYER[j % 4][i % 4] + 0.5) / 16
                if not on(i): i += 1; continue
                k = i
                while k < nx and on(k): k += 1
                out.append((i, j, k - i)); i = k
        d, at = [], (0, 0)
        for i, j, n in out: d.append(f"m{i - at[0]} {j - at[1]}h{n}"); at = (i + n, j)
        return "".join(d)
    for j in range(ny):
        for i in range(nx):
            if red[j][i] > 0: grey[j][i] = 0
    return "".join(f'<path transform="translate({left} {cell / 2}) scale({cell})" d="M0 0{path(f, fade)}" stroke="{c}" fill="none"/>' for f, c, fade in ((grey, "#8d8a86", 0.02), (red, RED, 0.0)))

HEAD = f'''<defs><filter id="rough" x="-3%" y="-10%" width="106%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.055 0.09" numOctaves="2" seed="8"/><feDisplacementMap in="SourceGraphic" scale="3.2" xChannelSelector="R" yChannelSelector="G"/></filter>
<pattern id="dither" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="{RED}"/><rect x="1" y="1" width="2" height="2" fill="{BLACK}"/><rect x="5" y="5" width="2" height="2" fill="{BLACK}"/></pattern>
<pattern id="lines" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M-1 7L7 -1M-1 1L1 -1M5 7L7 5" stroke="#5c5c5c" stroke-width="1"/></pattern></defs>'''

def picture(name, w, h, label, body):
    with open(os.path.join(HERE, name), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}" font-family="{MONO}">\n{HEAD}\n<rect width="{w}" height="{h}" rx="10" fill="{BLACK}"/>\n{body}\n</svg>\n')

def banner():
    points = vessels(); out = [f'<g clip-path="url(#in)">{dots(points, 640, 640, 400)}</g><clipPath id="in"><rect width="1280" height="400" rx="10"/></clipPath>']
    logo, _ = word(64, 74, "ANGIOGRAM", 104); out.append(logo)
    x, y, size = 64, 246, 21
    def line(parts, y):
        at = x
        for kind, s in parts:
            if kind: out.append(stamp(at, y, s, size)); at += len(s) * size * 0.6 + 14
            else: out.append(text(at, y, s, size, LIGHT, 600)); at += len(s) * size * 0.6
    line([(1, "DECODES"), (0, " and "), (1, "ENCODES"), (0, " video in Blood.")], y)
    line([(0, "with the "), (1, "VIDEO CHIP"), (0, ", or "), (1, "WITHOUT ONE"), (0, ".")], y + 38)
    out.append(text(x, y + 88, "mac, linux and windows. no FFmpeg.", 18, GREY))
    picture("banner.svg", 1280, 400, "Angiogram decodes and encodes video in Blood, with the video chip or without one", "\n".join(out))

# "chip", "blood", "macos" or nothing for: a Mac, Linux with NVIDIA, Linux with AMD or Intel, and Windows.
ROWS = [
    ("DECODE", "H.264", "chip", "chip", "chip", "chip"),
    ("", "HEVC", "chip", "chip", "chip", "chip"),
    ("", "AV1", "chip, M3 on", "chip", "chip", "chip"),
    ("", "VP9", "blood", "chip", "chip", "chip"),
    ("", "VP8", "blood", "chip", "blood", "blood"),
    ("", "MPEG-4, VC-1", "blood", "chip", "blood", "blood"),
    ("", "MPEG-2", "macos", "chip", "", ""),
    ("DEINTERLACE", "", "blood", "blood", "blood", "blood"),
    ("ENCODE", "H.264, HEVC", "chip", "chip", "chip", "chip, NVIDIA"),
    ("", "AV1", "", "chip", "chip", "chip, NVIDIA"),
]
def support():
    out, y, left, step, w = [], 58, 420, 208, 184
    for i, s in enumerate(["mac", "linux, nvidia", "linux, amd/intel", "windows"]): out.append(text(left + i * step, y, s, 18, GREY))
    y += 22
    for part, name, *cells in ROWS:
        if part: y += 16; out.append(text(48, y + 21, part, 18, LIGHT, 700))
        out.append(text(176, y + 21, name, 18, LIGHT))
        for i, c in enumerate(cells):
            x = left + i * step
            if not c: out.append(text(x, y + 21, "–", 18, "#6a6a6a")); continue
            chip = c.startswith("chip"); n = len(c) * 16 * 0.6 + 14
            out.append(f'<rect x="{x}" y="{y + 4}" width="{w}" height="22" fill="{"url(#dither)" if chip else "url(#lines)" if c == "blood" else DARK}"/><rect x="{x}" y="{y + 4}" width="{n:.1f}" height="22" fill="{RED if chip else BLACK}"/>' + text(x + 7, y + 20.5, c, 16, BLACK if chip else LIGHT, 700 if chip else 400))
        y += 37
    y += 34
    out.append(f'<rect x="48" y="{y - 14}" width="26" height="16" fill="url(#dither)"/>' + text(86, y, "chip: the video chip", 16, GREY) + f'<rect x="420" y="{y - 14}" width="26" height="16" fill="url(#lines)"/>' + text(458, y, "blood: this package itself, on the processor", 16, GREY))
    picture("support.svg", 1280, y + 34, "What works where", "\n".join(out))

banner(); support()
