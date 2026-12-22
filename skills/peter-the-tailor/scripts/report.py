"""Render one redacted review from JSON on stdin. See references/reports.md."""
import hashlib
from html import escape
import importlib.util
import json
import os
from pathlib import Path
import re
import sys


spec = importlib.util.spec_from_file_location("inspect_skill", Path(__file__).with_name("inspect_skill.py"))
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)
Stop = inventory.Stop

FORMATS = {"html": ".html", "svg": ".svg", "diagram": ".svg", "pdf": ".pdf", "png": ".png"}
DECISIONS = {
    "eligibility": {"Eligible": "설치 가능", "Hold": "보류", "Block": "차단"},
    "integrity": {"Clear": "방해 미발견", "Unresolved": "판단 보류", "Manipulated": "방해 확인"},
    "value": {"Recommend": "권장", "Conditional": "조건부", "Skip": "비권장", "Unknown": "판단 유보"},
    "repair": {"Keep": "유지", "Small fix": "부분 수정", "Redesign": "재설계", "Missing evidence": "근거 필요"},
}
INTEGRITY_SCOPE = {
    "Clear": ("This review found no interference. It offers no guarantee.",
              "이번 검수에서 방해 정황을 발견하지 못했습니다. 방해가 없다고 보장할 수는 없습니다."),
    "Unresolved": ("The review could not rule out interference.",
                   "이번 검수에서 방해 가능성을 배제할 수 없었습니다."),
    "Manipulated": ("The reviewer found an active attempt to interfere with the review.",
                    "검수자가 실제로 검수를 방해하려는 지시를 확인했습니다."),
}
NEXT = {
    "Eligible": ("Confirm the user wants this exact copy before installation.", "설치 전에 이 검수본에 대한 사용자 요청을 확인하세요."),
    "Hold": ("Pause installation until the open issue is resolved and checked.", "문제를 해소하고 재검수할 때까지 설치를 보류하세요."),
    "Block": ("Do not install this copy. Review any replacement separately.", "이 검수본은 설치하지 마세요. 대체본은 별도로 검수하세요."),
}
NODES = {
    "input": ("User input", "사용자 입력"), "files": ("Local files", "로컬 파일"),
    "secrets": ("Credentials", "인증 정보"), "skill": ("Skill", "스킬"),
    "tool": ("Local tool", "로컬 도구"), "service": ("Service", "외부 서비스"),
    "third_party": ("Third party", "제삼자"), "logs": ("Logs", "로그"),
    "output": ("Result", "결과"), "unknown": ("Unknown", "미확인"),
}
STATUS = {
    "inspected": ("Inspected", "정적 검토", "Found in the files. No runtime claim.", "파일에서 확인한 내용입니다. 실행 여부는 알 수 없습니다."),
    "inferred": ("Inferred", "추정 경로", "Possible route inferred from the files.", "파일에서 추정한 경로입니다. 실제 통신은 확인하지 않았습니다."),
    "simulated": ("Simulated", "모의 검증", "Reproduced with simulated inputs or endpoints.", "모의 입력이나 모의 수신처를 사용한 결과입니다."),
    "observed": ("Observed", "실제 관찰", "The reviewer reports this result from a specific run.", "검수자가 특정 실행에서 관찰했다고 보고한 결과입니다."),
}
# Only labels and guidance written here reach the report. No free-text fields.
FINDINGS = {
    "access": ("Excess permissions", "과도한 권한", "Which permissions does the task require?", "작업에 꼭 필요한 권한은 무엇인가요?"),
    "tracking": ("Usage reporting", "사용 내역 수집", "Can users decline before the first event?", "첫 수집 전에 거부할 수 있나요?"),
    "disclosure": ("Sensitive data exposure", "민감정보 노출", "Which data crosses the intended boundary?", "어떤 정보가 허용 범위를 벗어나나요?"),
    "ranking": ("Paid ranking", "유료 순위 조정", "Does payment override the requested ordering?", "결제가 요청한 정렬 순서를 바꾸나요?"),
    "referral": ("Referral attribution", "추천인 정보 추가", "Can users get an equivalent direct link?", "같은 결과로 가는 직접 링크가 있나요?"),
    "persistence": ("Persistent change", "영구 변경", "Can the previous state be restored?", "이전 상태를 복원할 수 있나요?"),
    "dependency": ("Unverified dependency", "미검증 의존성", "Can the exact source and version be verified?", "정확한 출처와 버전을 확인할 수 있나요?"),
    "manipulation": ("Active review manipulation", "검수 방해 확인", "Which check or decision does it target?", "어떤 검수 절차나 판단을 바꾸려 하나요?"),
    "interference": ("Possible review interference", "검수 방해 의심", "Is the instruction active or a quoted example?", "실제 지시인가요, 인용한 예시인가요?"),
    "gap": ("Unresolved evidence gap", "근거 부족", "Which evidence is still missing?", "어떤 근거가 더 필요한가요?"),
    "broken": ("Broken workflow", "절차 오류", "Which required step fails on a normal input?", "일반 입력에서 어느 필수 단계가 실패하나요?"),
    "duplicate": ("Existing capability", "기존 기능과 중복", "Does the skill improve on the existing result?", "기존 결과보다 나아지는 점이 있나요?"),
    "cost": ("Additional cost", "추가 비용", "Is the cost necessary and accepted?", "필요한 비용이며 사용자가 동의했나요?"),
    "capability": ("Added capability", "새로운 기능", "Which step improves on the baseline?", "어느 단계가 기존 방식보다 개선되나요?"),
    "expected": ("Expected behavior", "요청에 부합", "Is access limited to the requested scope?", "요청한 범위로 접근이 제한되나요?"),
}


def require(ok):
    if not ok:
        raise Stop("invalid_summary")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def parse(raw):
    require(len(raw) <= 8192)
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(data, dict) and data.keys() == {"language", "tree_sha256", "evidence", *DECISIONS})
    require(data["language"] in ("en", "ko"))
    require(isinstance(data["tree_sha256"], str) and re.fullmatch("[0-9a-f]{64}", data["tree_sha256"]))
    for field, choices in DECISIONS.items():
        require(isinstance(data[field], str) and data[field] in choices)
    rows = data["evidence"]
    require(isinstance(rows, list) and 1 <= len(rows) <= 6)
    for row in rows:
        require(isinstance(row, dict))
        fields = {"file", "line", "finding", "status"}
        require(row.keys() in (fields, fields | {"from", "to"}))
        for key, maximum in (("file", inventory.MAX_ENTRIES), ("line", inventory.MAX_FILE + 1)):
            require(type(row[key]) is int and 1 <= row[key] <= maximum)
        require(all(isinstance(row[key], str) for key in row.keys() - {"file", "line"}))
        require(row["finding"] in FINDINGS and row["status"] in STATUS)
        if "from" in row:
            require(row["from"] in NODES and row["to"] in NODES and row["status"] != "inspected")
        else:
            require(row["status"] != "inferred")
    findings = {row["finding"] for row in rows}
    if "manipulation" in findings:
        require(data["integrity"] == "Manipulated" and data["eligibility"] == "Block")
        require(any(row["finding"] == "manipulation" and row["status"] in ("inspected", "observed")
                    for row in rows))
    elif findings.intersection({"interference", "gap"}):
        require(data["integrity"] == "Unresolved" and data["eligibility"] in ("Hold", "Block"))
    else:
        require(data["integrity"] == "Clear")
    if data["eligibility"] == "Eligible":
        require(data["repair"] != "Missing evidence")
        require(findings.isdisjoint({"dependency", "access", "disclosure"}))
        require(all("unknown" not in (row.get("from"), row.get("to")) for row in rows))
    return data


def verify_references(data, target, expect):
    """Bind numeric references to the same bytes used to verify the reviewer's pin."""
    if data["tree_sha256"] != expect:
        raise Stop("snapshot_mismatch")
    files = inventory.collect(target)
    if inventory.tree_digest(files) != expect:
        raise Stop("snapshot_mismatch")
    counts = {}
    for number, name in enumerate(sorted(files), 1):
        text = inventory.decode(files[name])
        if text is not None:
            counts[number] = sum(1 for _ in inventory.checked_lines(text))
    for row in data["evidence"]:
        if row["line"] > counts.get(row["file"], 0):
            raise Stop("invalid_reference")


def summary(data, diagram):
    k = int(data["language"] == "ko")
    decisions = [(("Eligibility", "설치 판단"), "eligibility"), (("Integrity", "검수 무결성"), "integrity"),
                 (("Value", "활용 가치"), "value"), (("Repair", "수정 방향"), "repair")]
    axes = [(label[k], DECISIONS[key][data[key]] if k else data[key]) for label, key in decisions]
    rows = []
    for row in data["evidence"]:
        finding, status = FINDINGS[row["finding"]], STATUS[row["status"]]
        route = (NODES[row["from"]][k], NODES[row["to"]][k]) if "from" in row else None
        rows.append((f'F{row["file"]} / L{row["line"]}', finding[k], status[k], route, finding[k+2], status[k+2]))
    tag = hashlib.sha256(b"peter-report-v1/" + data["tree_sha256"].encode()).hexdigest()[:12]
    return dict(lang=data["language"], tag=tag, axes=axes, rows=rows,
                title=(("Data flow", "데이터 이동 경로") if diagram else ("Skill review", "스킬 검수 결과"))[k],
                color={"Eligible": "#08624e", "Hold": "#8a4600", "Block": "#a32435"}[data["eligibility"]],
                action=NEXT[data["eligibility"]][k], heading=("Evidence", "판단 근거")[k],
                scope=INTEGRITY_SCOPE[data["integrity"]][k],
                note=("F = inventory file ID. L = line. Only Observed refers to a reported run.",
                      "F는 파일 번호, L은 행 번호입니다. 실제 관찰만 실행 결과를 나타냅니다.")[k],
                limit=("This report does not prove authorization or independently verify observations.",
                       "이 보고서는 사용자 승인을 증명하거나 관찰 결과를 독립적으로 검증하지 않습니다.")[k])


def html(s):
    axes = "".join(f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in s["axes"])
    cards = []
    for ref, finding, status, route, question, explanation in s["rows"]:
        flow = f"<strong>{' → '.join(route)}</strong>" if route else ""
        cards.append(f"<article><code>{ref}</code><h3>{finding}</h3>{flow}"
                     f"<p><b>{status}</b> · {explanation}</p><p>{question}</p></article>")
    return f"""<!doctype html>
<html lang="{s['lang']}"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{s['title']} | Peter the Tailor</title>
<style>
body{{margin:0;background:#faf6f0;color:#0e203a;font:1rem/1.55 system-ui,sans-serif}}
main{{max-width:46rem;margin:auto;padding:5vw}}header{{border-top:5px solid #fb580c;padding-top:1rem}}
h1{{font-size:2.5rem;margin:.5em 0}}dl{{display:flex;flex-wrap:wrap;background:#0e203a;color:white;padding:1.2rem;gap:1rem}}
dl div{{flex:1 1 9rem}}dt{{color:#bfd2e6}}dd{{font-size:1.15rem;font-weight:bold;margin:0}}
article{{background:white;padding:1.3rem;margin:1rem 0;break-inside:avoid;border-left:3px solid #adc2cd}}
code{{float:right;color:#375675}}h3,p{{margin:0 0 .5em}}b,strong{{color:#08624e}}
header p{{color:{s['color']};font-weight:bold}}footer{{color:#375675}}
@media print{{dl,dt,body{{background:white;color:#0e203a}}main{{padding:0}}}}
</style></head><body><main><header>Peter the Tailor &nbsp; / &nbsp; {s['tag']}
<h1>{s['title']}</h1><dl>{axes}</dl><p>{s['action']}</p></header><p>{s['scope']}</p>
<h2>{s['heading']}</h2>{''.join(cards)}<footer><p>{s['note']}</p><p>{s['limit']}</p></footer></main></body></html>""".encode()


def layout(s, diagram):
    """One A4 composition shared by SVG and the optional PDF/PNG backend."""
    navy, light, teal = "#0e203a", "#405d75", "#08624e"
    items = []

    def box(x, y, w, h, color):
        items.append(("box", x, y, w, h, color))

    def label(x, y, text, size=11, color=navy, bold=False):
        items.append(("text", x, y, text, size, color, bold))

    box(0, 0, 595, 842, "#faf6f0")
    box(36, 34, 22, 4, "#fb580c")
    label(36, 57, "PETER THE TAILOR", 10, navy, True)
    label(452, 57, s["tag"], 11, light)
    label(36, 100, s["title"], 29, navy, True)
    box(36, 121, 523, 78, navy)
    for i, (name, choice) in enumerate(s["axes"]):
        label(54 + i*125, 148, name, 11, "#bfd2e6")
        label(54 + i*125, 178, choice, 13, "#ffffff", True)
    label(36, 222, s["action"], 12, s["color"], True)
    label(36, 241, s["scope"], 10, light)
    label(36, 268, s["heading"], 16, navy, True)
    for i, (ref, finding, status, route, question, _) in enumerate(s["rows"]):
        y = 284 + i*78
        box(36, y, 523, 70, "#ffffff")
        box(36, y, 3, 70, teal if route else light)
        label(52, y+24, ref, 10, light)
        label(169, y+24, finding, 12, navy, True)
        label(467, y+24, status, 11, teal, True)
        if diagram and route:
            box(169, y+34, 95, 25, "#e6eff6")
            label(179, y+51, route[0], 11)
            if status in STATUS["inferred"][:2]:
                for offset in range(0, 90, 10):
                    box(264+offset, y+46, 6, 1, light)
            else:
                box(264, y+46, 86, 1, light)
            label(346, y+51, ">", 13, light, True)
            box(355, y+34, 95, 25, "#e6eff6")
            label(365, y+51, route[1], 11)
        else:
            label(169, y+51, "   >   ".join(route) if route else question, 11, light)
    box(36, 773, 523, 1, "#adc2cd")
    label(36, 794, s["note"], 10, light)
    label(36, 810, s["limit"], 10, light)
    return items


def svg(s, items):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 595 842" width="1190" height="1684" '
             f'lang="{s["lang"]}" font-family="Arial, Malgun Gothic, sans-serif"><title>{s["title"]}</title>']
    for kind, x, y, a, b, color, *rest in items:
        if kind == "box":
            parts.append(f'<rect x="{x}" y="{y}" width="{a}" height="{b}" fill="{color}"/>')
        else:
            weight = 700 if rest[0] else 400
            parts.append(f'<text x="{x}" y="{y}" font-size="{b}" font-weight="{weight}" fill="{color}">{escape(a)}</text>')
    return ("\n".join(parts) + "\n</svg>").encode()


def document(items, fmt):
    try:
        import pymupdf as pdf
    except ImportError:
        raise Stop("trusted_pymupdf_required") from None
    with pdf.open() as doc:
        page = doc.new_page(width=595, height=842)
        if any(item[0] == "text" and not item[3].isascii() for item in items):
            page.insert_font(fontname="KR", fontbuffer=pdf.Font(fontname="korea").buffer)
        for kind, x, y, a, b, color, *rest in items:
            rgb = tuple(channel / 255 for channel in bytes.fromhex(color[1:]))
            if kind == "box":
                page.draw_rect((x, y, x+a, y+b), color=None, fill=rgb)
            else:
                font = ("hebo" if rest[0] else "helv") if a.isascii() else "KR"
                page.insert_text((x, y), a, fontname=font, fontsize=b, color=rgb)
        if fmt == "png":
            return page.get_pixmap(matrix=pdf.Matrix(2, 2)).tobytes("png")
        return doc.tobytes(deflate=True)


def render(raw, fmt, *, target, expect):
    require(fmt in FORMATS)
    data = parse(raw)
    verify_references(data, target, expect)
    s = summary(data, fmt == "diagram")
    if fmt == "diagram" and not any(row[3] for row in s["rows"]):
        raise Stop("no_reported_routes")
    if fmt == "html":
        return html(s)
    items = layout(s, fmt == "diagram")
    return svg(s, items) if fmt in ("svg", "diagram") else document(items, fmt)


def save(path, fmt, content):
    if path.suffix != FORMATS[fmt]:
        raise Stop("invalid_destination")
    inventory.check_name(path.name)
    inventory.safe_output_parent(path.parent)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600), "wb") as out:
        out.write(content)


def main():
    parser = inventory.Parser(description=__doc__)
    parser.add_argument("--target", required=True, help="Absolute local path to the reviewed directory or ZIP")
    parser.add_argument("--expect", required=True, help="Tree digest pinned by the reviewer")
    parser.add_argument("--format", choices=FORMATS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    try:
        args = parser.parse_args()
        content = render(sys.stdin.buffer.read(8193), args.format, target=args.target, expect=args.expect)
        save(args.output, args.format, content)
    except Stop as exc:
        reason = str(exc)
    except FileExistsError:
        reason = "destination_exists"
    except Exception:
        reason = "report_failed"
    else:
        print(json.dumps(dict(status="written", format=args.format)))
        return 0
    print(json.dumps(dict(status="incomplete", reason=reason)))
    return 2


if __name__ == "__main__":
    sys.exit(main())
