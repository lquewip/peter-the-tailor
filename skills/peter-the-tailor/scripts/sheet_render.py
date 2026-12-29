"""Offline renderer for the fixed A4 sheet. No markup or images from the candidate."""
from collections import defaultdict
from html import escape
from math import ceil, hypot
from struct import pack
import zlib


def shapes(items, lettering):
    for kind, *args in items:
        if kind == "paper":
            continue
        if kind == "path":
            points, weight, color = args
            yield [points], color, weight, None
        else:
            x, y, text, size, face, color = args
            weight = size*.04 if face == "display" else 0
            yield lettering(x, y, text, size, face), color, weight, text


def svg(sheet, items, lettering):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 595 842" width="1190" '
             f'height="1684" lang="{sheet["lang"]}"><title>{escape(sheet["title"])}</title>',
             f'<rect width="595" height="842" fill="{items[0][1]}"/>']
    for paths, color, weight, label in shapes(items, lettering):
        ops = []
        for path in paths:
            for i, pts in enumerate(path):
                cmd = "M" if i == 0 else {2: "L", 4: "Q", 6: "C"}[len(pts)]
                ops.append(cmd + " ".join(f"{v:.2f}" for v in pts))
            if label is not None:
                ops.append("Z")
        attrs = f'fill="{color}" aria-label="{escape(label)}"' if label is not None else 'fill="none"'
        if weight:
            attrs += f' stroke="{color}" stroke-width="{weight}" stroke-linejoin="round"'
        parts.append(f'<path {attrs} d="{"".join(ops)}"/>')
    return ("\n".join(parts) + "\n</svg>").encode()


def segments(path):
    """Flatten short glyph quadratics and longer signature cubics in page units."""
    x, y = path[0]
    for pts in path[1:]:
        if len(pts) == 2:
            yield x, y, *pts
        else:
            a, b, *_, u, v = pts
            prev = x, y
            steps = 4 if len(pts) == 4 else 24
            for i in range(1, steps+1):
                t = i/steps
                s = 1-t
                if len(pts) == 4:
                    end = s*s*x+2*t*s*a+t*t*u, s*s*y+2*t*s*b+t*t*v
                else:
                    c, d = pts[2:4]
                    end = (s**3*x+3*s*s*t*a+3*s*t*t*c+t**3*u,
                           s**3*y+3*s*s*t*b+3*s*t*t*d+t**3*v)
                yield *prev, *end
                prev = end
        x, y = pts[-2:]


def edges(paths, stroke):
    for path in paths:
        for x, y, u, v in segments(path):
            if not stroke:
                yield x, y, u, v
            elif (length := hypot(u-x, v-y)):
                dx, dy = (v-y)*stroke/(2*length), (x-u)*stroke/(2*length)
                corners = [(x+dx, y+dy), (u+dx, v+dy), (u-dx, v-dy), (x-dx, y-dy)]
                for i, point in enumerate(corners):
                    yield *corners[i-1], *point


WIDTH, HEIGHT = 1190, 1684
SAMPLES = 6  # vertical samples per pixel, fractional horizontal coverage


def fill(pixels, paths, color, stroke):
    # Nonzero winding keeps holes open even for overlapping Hangul components.
    scale = 2*SAMPLES
    rows = defaultdict(list)
    for x, y, u, v in edges(paths, stroke):
        if v == y:
            continue
        direction = 1 if v > y else -1
        start, stop = sorted((ceil(y*scale-.5), ceil(v*scale-.5)))
        slope = (u-x)/(v-y)
        for row in range(max(0, start), min(stop, HEIGHT*SAMPLES)):
            rows[row].append((2*(x + ((row+.5)/scale-y)*slope), direction))

    ink = bytes.fromhex(color[1:])
    coverage = defaultdict(float)
    for row, events in rows.items():
        winding = 0
        for x, delta in sorted(events):
            if winding == 0:
                left = max(0, x)
            winding += delta
            if winding == 0:
                right = min(WIDTH, x)
                for col in range(int(left), ceil(right)):
                    coverage[(row//SAMPLES)*WIDTH + col] += min(col+1, right)-max(col, left)
    for pos, amount in coverage.items():
        alpha = min(1, amount/SAMPLES)
        for i, channel in enumerate(ink, 3*pos):
            pixels[i] = round(channel*alpha + pixels[i]*(1-alpha))


def chunk(tag, content):
    return pack(">I", len(content)) + tag + content + pack(">I", zlib.crc32(tag+content))


def png(items, lettering):
    pixels = bytearray.fromhex(items[0][1][1:]) * (WIDTH*HEIGHT)
    for paths, color, weight, label in shapes(items, lettering):
        if label is not None:
            fill(pixels, paths, color, 0)
        if weight:
            fill(pixels, paths, color, weight)
    stride = WIDTH*3
    rows = b"".join(b"\0"+pixels[i:i+stride] for i in range(0, len(pixels), stride))
    header = pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
