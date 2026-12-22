"""The shop's A4 form. Geometry is trusted stationery, never part of the input."""
import gzip
import hashlib
from html import escape
from pathlib import Path


PAPER = "#fbf8ef"
INK = "#252e30"
PEN = "#244976"
RULE = "#888371"
FAINT = "#c8c0a9"
SEAL = "#973e2d"


def typeface(filename, digest):
    # Load just these pinned font resources. No discovery, system install or download.
    folder = Path(__file__).resolve().parents[1] / "assets" / "fonts"
    with (folder / filename).open("rb") as font:
        raw = font.read(2097153)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("font_mismatch")
    return gzip.decompress(raw)


def lettering(items, x, y, text, size, face="body", ink=INK):
    items.append(("text", x, y, text, size, face, ink))


def stroke(items, points, weight=.55, ink=INK):
    """Each segment is either an endpoint or two control points and an endpoint."""
    items.append(("path", points, weight, ink))


def sign(items):
    # A continuous pen stroke and a separate capital P and crossbar.
    def pen(*points, weight=1.15):
        stroke(items, points, weight, PEN)
    pen((446, 746), (454, 732, 467, 707, 460, 721), (452, 739, 442, 760, 448, 748), weight=1.55)
    pen((440, 739), (441, 724, 476, 704, 474, 721), (473, 731, 459, 737, 453, 736),
        (449, 735, 455, 733, 461, 734))
    pen((458, 745), (472, 741, 478, 729, 470, 735), (462, 743, 466, 751, 479, 737),
        (486, 730, 491, 715, 486, 724), (479, 737, 471, 756, 488, 740),
        (503, 728, 494, 731, 489, 738), (482, 749, 495, 745, 501, 736),
        (507, 727, 499, 743, 498, 745), (509, 727, 507, 736, 513, 736),
        (518, 736, 522, 732, 529, 729), weight=1.4)
    pen((468, 732), (490, 730), (499, 728), weight=.85)
    pen((435, 754), (468, 749, 510, 744, 534, 746), (517, 747, 493, 750, 481, 752), weight=.82)


def form(s):
    """Six fixed review boxes. No averages, generated decorations or variable font sizes."""
    k = s["lang"] == "ko"
    items = [("paper", PAPER)]

    def line(x, y, u, v, weight=.55, ink=RULE):
        stroke(items, [(x, y), (u, v)], weight, ink)

    def frame(x, y, w, h, weight=.6, color=INK):
        stroke(items, [(x, y), (x+w, y), (x+w, y+h), (x, y+h), (x, y)], weight, color)

    def text(x, y, value, size=11, face="body", color=INK):
        lettering(items, x, y, value, size, face, color)

    notes = s.get("notes", {})
    blank = s.get("blank", False)
    text(37, 48, "Peter", 24, "display")
    text(96, 48, "the", 17, "italic")
    text(122, 48, "Tailor", 24, "display")
    text(375, 45, "스킬 검수 요약" if k else "SKILL REVIEW", 9.5, "body", INK)
    line(455, 36, 455, 47)
    text(477, 45, notes.get("date", "").replace("-", ". "), 10, "type", INK)
    line(38, 63, 557, 63, 1.05, INK)

    if not blank:
        text(38, 101, notes.get("subject") or s["subject"], 21, "display")
        name, choice = s["axes"][0]
        stamp = s["color"]
        frame(435, 78, 121, 36, 1.16, stamp)
        frame(438, 81, 115, 30, .45, stamp)
        if k:
            value = choice if choice == "설치 가능" else "설치 " + choice
            text(464, 101, value, 14.5, "display", stamp)
        else:
            text(447, 100, name, 8.6, "body", stamp)
            text(495, 101, choice, 14, "display", stamp)
    else:
        line(38, 106, 345, 106, .6)
        text(450, 101, "설치 판단" if k else "Eligibility", 11)
    for x, idx, space in [(39, 2, 49), (190, 3, 49), (349, 1, 62)]:
        name, value = s["axes"][idx]
        text(x, 130, name, 9.5, "body", INK)
        if not blank:
            text(x+space, 130, value, 10, "display", PEN)

    for i, (name, score, lines, refs) in enumerate(s["scores"]):
        x = 38 + (i % 2)*265
        y = 150 + (i//2)*125
        frame(x, y, 254, 114, .69, RULE)
        text(x+14, y+27, name, 12.5, "display")
        if not blank:
            if score is None:
                text(x+188, y+27, "미평가" if k else "Unrated", 11, "body", RULE)
            else:
                ink = SEAL if score <= 2 else PEN
                text(x+200, y+31, str(score), 34, "pen", ink)
                text(x+218, y+30, "/ 5", 18, "pen", ink)
        line(x+14, y+40, x+240, y+40, .48, FAINT)
        if not blank:
            for j, sentence in enumerate(lines):
                text(x+14, y+59+j*16, sentence, 10.4, "entry", INK)
            if refs:
                text(x+14, y+105, refs, 8, "type", PEN)

    text(38, 543, "검수 근거" if k else "Evidence", 11.5, "display")
    text(163, 543, s["note"], 8, "body", INK)
    line(38, 552, 557, 552, .55)
    if not blank:
        for i, (eid, ref, finding, status, route, _, _) in enumerate(s["rows"]):
            y = 568 + 15*i
            # Leave room for the widest reference, E06 F512 / L2097152.
            text(39, y, f"{eid} {ref}", 8.5, "type", PEN)
            text(142, y, status, 8.6, "body", PEN)
            text(188, y, notes["observations"][i] if notes else finding, 9.1)
            if route:
                text(432, y, " > ".join(route), 8.6, "body", PEN)

    line(38, 660, 557, 660, 1, INK)
    text(38, 686, "피터의 한마디" if k else "A note from Peter", 14, "display")
    if not blank:
        for i, sentence in enumerate(s["advice"]):
            text(39, 710+i*22, sentence, 16.8 if k else 15.4, "pen", PEN)
        sign(items)
    line(38, 775, 557, 775, .55, RULE)
    if not blank:
        text(38, 791, s["scope"], 8.3, "body")
        text(38, 805, s["limit"], 8.3, "body")
        text(480, 805, s["tag"], 9.3, "type", PEN)
    return items


def svg(s, items):
    fonts = {"display": "Times New Roman,Gowun Batang,Batang,serif", "italic": "Times New Roman,serif",
             "serif": "Georgia,serif", "type": "Courier New,monospace",
             "entry": "Gowun Batang,Batang,serif", "body": "Gowun Batang,Batang,serif",
             "pen": "Nanum Pen Script,Nanum Pen,Segoe Print,Batang,serif"}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 595 842" width="100%" '
             f'lang="{s["lang"]}"><title>{s["title"]}</title>']
    for kind, *args in items:
        if kind == "paper":
            parts.append(f'<rect width="595" height="842" fill="{args[0]}"/>')
        elif kind == "path":
            points, width, ink = args
            path = " ".join(("M" if i == 0 else "L" if len(p)==2 else "C")
                            + " ".join(f"{v:.2f}" for v in p) for i,p in enumerate(points))
            parts.append(f'<path d="{path}" stroke="{ink}" stroke-width="{width:.3f}" fill="none"/>')
        else:
            x, y, value, size, face, color = args
            weight = 700 if face == "display" else 400
            style = "italic" if face == "italic" else "normal"
            if face == "pen":
                size = 12 if x == 39 else 24 if size == 34 else 13
            parts.append(f'<text x="{x}" y="{y}" font-family="{fonts[face]}" font-size="{size}" '
                         f'font-weight="{weight}" font-style="{style}" fill="{color}">{escape(value)}</text>')
    return ("\n".join(parts) + "\n</svg>").encode()


def document(items, fmt, pdf):
    def rgb(color):
        return tuple(v/255 for v in bytes.fromhex(color[1:]))
    fonts = dict(display="tibo", italic="tiit", serif="tiro", type="cour", body="Book", entry="Book", pen="Pen")
    with pdf.open() as doc:
        page = doc.new_page(width=595, height=842)
        book = typeface("GowunBatang-Regular.ttf.gz", "53a66088e50c2fb3e658eaa691a92b978531d98ef9fc23b598efca2acafd5165")
        pen = typeface("NanumPenScript-Regular.ttf.gz", "97a4915bce62c500c22430e054445bf444246e0845905632d259cd0f011584ca")
        page.insert_font(fontname="Book", fontbuffer=book)
        page.insert_font(fontname="Pen", fontbuffer=pen)
        measures = {"Book": pdf.Font(fontbuffer=book), "Pen": pdf.Font(fontbuffer=pen)}
        for kind, *args in items:
            if kind == "paper":
                page.draw_rect(page.rect, color=None, fill=rgb(args[0]))
            elif kind == "path":
                points, weight, color = args
                shape = page.new_shape()
                last = points[0]
                for pt in points[1:]:
                    if len(pt) == 2:
                        shape.draw_line(last, pt)
                    else:
                        shape.draw_bezier(last, pt[:2], pt[2:4], pt[4:])
                    last = pt[-2:]
                shape.finish(width=weight, color=rgb(color), closePath=False)
                shape.commit()
            else:
                x, y, text, size, face, color = args
                font = fonts[face] if text.isascii() or face=="pen" else "Book"
                bold = face=="display" and font=="Book"
                if font in measures:
                    if not all(measures[font].has_glyph(ord(c)) for c in text):
                        raise ValueError("missing_glyph")
                    if face == "pen" and x == 39:
                        max_width = 510 if y == 710 else 390
                        size = min(size, max_width / measures[font].text_length(text, fontsize=1))
                page.insert_text((x, y), text, fontsize=size, fontname=font, color=rgb(color), fill=rgb(color),
                                 render_mode=2 if bold else 0, border_width=.035 if bold else 0)
        doc.subset_fonts()
        if fmt == "png":
            return page.get_pixmap(matrix=pdf.Matrix(2, 2)).tobytes("png")
        return doc.tobytes(deflate=True, garbage=3)
