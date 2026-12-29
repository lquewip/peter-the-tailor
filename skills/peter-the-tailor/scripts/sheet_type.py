"""Outlines for the two digest-checked shop fonts only. Never read candidate fonts.

Both faces use 1000 units per em, a BMP format 4 map, long loca offsets,
full horizontal metrics and translation-only composites. No font programs run.
"""
from bisect import bisect_left
from itertools import accumulate
from struct import unpack_from


class Face:
    def __init__(self, data):
        self.data = data
        self.cache = {}
        tables = {}
        for i in range(self.u16(4)):
            name, _, start, _ = unpack_from(">4sIII", data, 12 + 16*i)
            tables[name] = start
        self.metrics = tables[b"hmtx"]
        self.outlines = tables[b"glyf"]
        self.locations = tables[b"loca"]
        cmap = tables[b"cmap"]
        self.mapping = cmap + unpack_from(">I", data, cmap+8)[0]
        count = self.u16(self.mapping+6)//2
        self.ends = unpack_from(f">{count}H", data, self.mapping+14)
        if (self.u16(self.mapping) != 4 or self.u16(tables[b"head"]+18) != 1000
                or self.u16(tables[b"head"]+50) != 1):
            raise ValueError("unsupported_sheet_font")

    def u16(self, pos):
        return unpack_from(">H", self.data, pos)[0]

    def glyph(self, char):
        code = ord(char)
        i = bisect_left(self.ends, code)
        stride = len(self.ends)*2
        p = self.mapping + 16 + stride + 2*i
        if i >= len(self.ends) or code < self.u16(p):
            raise ValueError("missing_glyph")
        delta = self.u16(p + stride)
        p += 2*stride
        offset = self.u16(p)
        if offset:
            code = self.u16(p + offset + 2*(code-self.u16(p-2*stride)))
        number = (code+delta) & 65535
        if not code or not number:
            raise ValueError("missing_glyph")
        return number

    def contours(self, number):
        if number not in self.cache:
            self.cache[number] = list(self.read(number))
        return self.cache[number]

    def read(self, number):
        start, end = unpack_from(">II", self.data, self.locations + 4*number)
        if start == end:
            return
        p = self.outlines + start
        count = unpack_from(">h", self.data, p)[0]
        p += 10
        if count < 0:
            while True:
                flags, child = unpack_from(">HH", self.data, p)
                if not flags & 2 or flags & (8 | 64 | 128):
                    raise ValueError("unsupported_component")
                dx, dy = unpack_from(">hh" if flags & 1 else ">bb", self.data, p+4)
                for ring in self.contours(child):
                    yield [(x+dx, y+dy, on) for x, y, on in ring]
                if not flags & 32:
                    return
                p += 8 if flags & 1 else 6
        ends = unpack_from(f">{count}H", self.data, p)
        p += 2*count
        p += 2 + self.u16(p)  # skip hinting instructions
        flags = []
        while len(flags) <= ends[-1]:
            flag = self.data[p]
            p += 1
            flags.append(flag)
            if flag & 8:
                flags.extend([flag]*self.data[p])
                p += 1

        def coordinates(short, same):
            nonlocal p
            for flag in flags:
                if flag & short:
                    yield self.data[p] if flag & same else -self.data[p]
                    p += 1
                elif flag & same:
                    yield 0
                else:
                    yield unpack_from(">h", self.data, p)[0]
                    p += 2

        xs = list(accumulate(coordinates(2, 16)))
        ys = list(accumulate(coordinates(4, 32)))
        first = 0
        for last in ends:
            yield [(xs[i], ys[i], flags[i] & 1) for i in range(first, last+1)]
            first = last+1


def curves(ring):
    """Start on the curve, inserting the implied midpoints between controls."""
    points = []
    for i, (x, y, on) in enumerate(ring):
        u, v, prev = ring[i-1]
        if not prev and not on:
            points.append(((x+u)/2, (y+v)/2, True))
        points.append((x, y, on))
    if not points[0][2]:
        points.insert(0, points.pop())
    control = ()
    for x, y, on in points + points[:1]:
        if on:
            yield control + (x, y)
            control = ()
        else:
            control = (x, y)


def lettering(faces, x, y, text, size, face):
    font = faces[face == "pen"]
    glyphs = [font.glyph(c) for c in text]
    widths = [font.u16(font.metrics + 4*g) for g in glyphs]
    scale = size/1000
    if face == "pen" and x == 39:
        scale = min(scale, (510 if y == 710 else 390)/sum(widths))
    slant = .22 if face == "italic" else 0
    paths = []
    for number, width in zip(glyphs, widths):
        for ring in font.contours(number):
            pts = [(x + (u+slant*v)*scale, y - v*scale, on) for u, v, on in ring]
            paths.append(list(curves(pts)))
        x += width*scale
    return paths
