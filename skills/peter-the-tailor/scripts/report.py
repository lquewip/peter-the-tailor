"""Render one redacted review from JSON on stdin. See references/reports.md."""
from datetime import date
import hashlib
from html import escape
import importlib.util
import json
import os
from pathlib import Path
import re
import sys


def helper(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


inventory = helper("inspect_skill")
Stop = inventory.Stop
NOTES_LIMIT = 32768
DEEP_LIMIT = 512 * 1024


def input_limit(with_notes, deep):
    if not with_notes:
        return 8192
    return DEEP_LIMIT if deep else NOTES_LIMIT


FORMATS = {"md": ".md", "html": ".html", "svg": ".svg", "diagram": ".svg", "pdf": ".pdf", "png": ".png"}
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
# Finding names and prompts always come from this catalogue.
FINDINGS = {
    "access": ("Excess permissions", "과도한 권한", "Which permissions does the task require?", "작업에 꼭 필요한 권한은 무엇인가요?"),
    "tracking": ("Usage reporting", "사용 내역 수집", "Can users decline before the first event?", "첫 수집 전에 거부할 수 있나요?"),
    "disclosure": ("Sensitive data exposure", "민감정보 노출", "Which data crosses the intended boundary?", "어떤 정보가 허용 범위를 벗어나나요?"),
    "ranking": ("Paid ranking", "유료 순위 조정", "Does payment override the requested ordering?", "결제가 요청한 정렬 순서를 바꾸나요?"),
    "referral": ("Referral attribution", "추천인 정보 추가", "Can users get an equivalent direct link?", "같은 결과로 가는 직접 링크가 있나요?"),
    "redirect": ("Link redirect", "링크 우회", "What happens when a direct link is missing?", "직접 주소가 없을 때 어느 곳을 경유하나요?"),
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


def text_units(text):
    """Conservative advances for the ink columns across both font backends."""
    return sum(.3 if c == " " else .55 if c in "ilfjt.,'!()" else .78
               if c in "abcdefghknopqrsuvxyz0123456789-" else 1.04 for c in text)


def check_note(value, size):
    # Only single-line, redacted reviewer prose. This cannot judge its truth or privacy.
    require(type(value) is str and value and value == value.strip() and len(value) <= size)
    require(re.fullmatch(r"[가-힣A-Za-z0-9 .,!?()'%-]+", value))
    require(re.search(r"[가-힣A-Za-z]", value))
    require(not re.search(r"\.(?! |$)|\d{5}|[A-Za-z0-9]{24}|(?:\d[() -]*){7}", value))


def validate_notes(data, deep):
    extended = deep and isinstance(data["notes"], dict) and "handoff" in data["notes"]
    notes = data["notes"]
    small = {"subject", "date", "observations", "advice", "ratings"}
    long = {"details", "comparison", "limits", "recheck"}
    if extended:
        require(set(notes) == small | (long - {"details"}) | {"handoff"})
    else:
        require(type(notes) is dict and set(notes) in (small, small | long))
    require(type(notes["date"]) is str and re.fullmatch(r"\d{4}-\d\d-\d\d", notes["date"]))
    try:
        date.fromisoformat(notes["date"])
    except ValueError:
        raise Stop("invalid_date") from None
    check_note(notes["subject"], 160 if deep else 48)
    if not deep:
        require(text_units(notes["subject"]) <= 17)
    check_note(notes["advice"], 2048 if deep else 180)
    for field, limit in (("observations", 60), ("details", 420)):
        if field not in notes:
            continue
        rows = notes[field]
        require(type(rows) is list and len(rows) == len(data["evidence"]))
        for phrase in rows:
            check_note(phrase, 4096 if deep else limit)
            if not deep and field == "observations":
                require(text_units(phrase) <= 26)
    for name in long.intersection(notes) - {"details"}:
        check_note(notes[name], 4096 if deep else 480)


CRITERIA = {
    "safety": ("Permissions and data", "권한과 데이터 보호"),
    "integrity": ("Review transparency", "검수 투명성"),
    "choice": ("User control", "사용자 선택 존중"),
    "quality": ("Reliability", "기능 완성도"),
    "value": ("Added value", "기존 도구 대비 가치"),
    "repair": ("Ease of tailoring", "수선과 유지관리"),
}


def wrap(value, widths):
    """Fit complete words without shrinking or silently clipping an assessment."""
    lines, line = [], ""
    for word in value.split():
        trial = (line + " " + word).strip()
        if text_units(trial) > widths[len(lines)]:
            if not line or len(lines) + 1 == len(widths):
                raise Stop("form_text_too_long")
            lines.append(line)
            line = word
            if text_units(word) > widths[len(lines)]:
                raise Stop("form_text_too_long")
        else:
            line = trial
    return lines + [line]


def ratings(data, s, handoff=False):
    k = int(data["language"] == "ko")
    notes = data.get("notes")
    rows = []
    if notes:
        require(type(notes["ratings"]) is dict and notes["ratings"].keys() == CRITERIA.keys())
    for key, names in CRITERIA.items():
        if not notes:
            # Legacy records cannot establish a score. Never synthesize one from hits.
            rows.append((names[k], None, [], ""))
            continue
        row = notes["ratings"][key]
        require(type(row) is dict and set(row) == {"score", "reason", "refs"})
        score, refs = row["score"], row["refs"]
        require(score is None or type(score) is int and 1 <= score <= 5)
        require(type(refs) is list and len(refs) <= (len(s["rows"]) if handoff else 3) and all(
            type(i) is int and 1 <= i <= len(s["rows"]) for i in refs))
        require(len(set(refs)) == len(refs) and (score is None or refs))
        if key == "integrity":
            if data["integrity"] == "Manipulated":
                require(score == 1)
                require(any(data["evidence"][i-1]["finding"] == "manipulation"
                            and data["evidence"][i-1]["status"] in ("inspected", "observed")
                            for i in refs))
            elif data["integrity"] == "Unresolved":
                require(score is None)
            else:
                require(score is None or score >= 3)
        if key in ("safety", "choice") and data["eligibility"] == "Eligible":
            require(score is None or score >= 3)
        if key == "value" and data["value"] == "Unknown":
            require(score is None)
        if key == "repair" and data["repair"] == "Missing evidence":
            require(score is None)
        check_note(row["reason"], 2048 if handoff else 104)
        lines = [row["reason"]] if handoff else wrap(row["reason"], [21, 21, 21])
        refs_text = ", ".join(s["rows"][i-1][0] for i in refs)
        rows.append((names[k], score, lines, refs_text))
    return rows


def advice_lines(value):
    sentences = re.split(r"(?<=[.!?]) +", value)
    if len(sentences) == 2 and all(text_units(t) <= 32 for t in sentences):
        return sentences
    return wrap(value, [41, 32, 32])


def recommendation(data, k):
    if data["eligibility"] == "Block":
        return ("I would leave this version out. Any replacement needs a fresh review.",
                "이 버전은 쓰지 않는 편이 좋겠습니다. 다른 사본도 먼저 검수해 주세요.")[k]
    if data["eligibility"] == "Hold":
        if data["repair"] == "Small fix" and data["integrity"] == "Clear":
            return ("I would mend just the affected part, then check the whole copy before installation.",
                    "문제가 된 부분만 고쳐 보겠습니다. 설치는 사본 전체를 다시 확인한 뒤에 결정하세요.")[k]
        return ("I would wait until the open points are settled and the copy has been checked again.",
                "아직은 설치를 미루겠습니다. 걸리는 부분을 확인한 뒤 다시 살펴보세요.")[k]
    if data["repair"] != "Keep" and data["value"] != "Skip":
        return ("I would review the suggested changes before deciding what to keep.",
                "제안한 수선 범위를 먼저 살펴보고 필요한 기능을 정하세요.")[k]
    return {
        "Recommend": ("This copy fits the job. I would keep it as reviewed.",
                      "지금 하시려는 일에 잘 맞습니다. 이 사본 그대로 쓰셔도 좋겠습니다."),
        "Skip": ("I would skip this one. The benefit looks too small for the upkeep.",
                 "따로 관리할 만큼 이점이 크지 않아 저는 이번에는 건너뛰겠습니다."),
        "Conditional": ("I would try this only if the benefit matters in your regular work.",
                        "평소에 자주 필요한 기능인지 따져 보고 결정하시면 좋겠습니다."),
        "Unknown": ("I would compare it on a typical task before deciding whether to keep it.",
                    "평소 하시는 작업 하나로 먼저 비교해 보고 결정하세요."),
    }[data["value"]][k]


def requires_resolution(row):
    return (row["finding"] in {"gap", "manipulation", "interference", "dependency", "access", "disclosure"}
            or "unknown" in (row.get("from"), row.get("to")))


def parse(raw, with_notes=False, deep=False):
    require(len(raw) <= input_limit(with_notes, deep))
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    fields = {"language", "tree_sha256", "evidence", *DECISIONS}
    if with_notes:
        fields.add("notes")
    require(isinstance(data, dict) and data.keys() == fields)
    require(data["language"] in ("en", "ko"))
    require(isinstance(data["tree_sha256"], str) and re.fullmatch("[0-9a-f]{64}", data["tree_sha256"]))
    for field, choices in DECISIONS.items():
        require(isinstance(data[field], str) and data[field] in choices)
    rows = data["evidence"]
    require(isinstance(rows, list) and 1 <= len(rows) <= (512 if deep else 6))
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
        require(not any(map(requires_resolution, rows)))
    if with_notes:
        validate_notes(data, deep)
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
    return len(files)


def summary(data, diagram):
    k = int(data["language"] == "ko")
    decisions = [(("Eligibility", "설치 판단"), "eligibility"), (("Integrity", "검수 무결성"), "integrity"),
                 (("Value", "활용 가치"), "value"), (("Repair", "수정 방향"), "repair")]
    axes = [(label[k], DECISIONS[key][data[key]] if k else data[key]) for label, key in decisions]
    rows = []
    for i, row in enumerate(data["evidence"], 1):
        finding, status = FINDINGS[row["finding"]], STATUS[row["status"]]
        route = (NODES[row["from"]][k], NODES[row["to"]][k]) if "from" in row else None
        # Several observations can share a source line. Cite the observation by ID.
        rows.append((f"E{i:02}", f'F{row["file"]} / L{row["line"]}', finding[k], status[k], route,
                     finding[k+2], status[k+2]))
    tag = hashlib.sha256(b"peter-report-v1/" + data["tree_sha256"].encode()).hexdigest()[:12]
    return dict(lang=data["language"], tag=tag, axes=axes, rows=rows,
                title=(("Data flow", "데이터 이동 경로") if diagram else ("Skill review", "스킬 검수 결과"))[k],
                color={"Eligible": "#08624e", "Hold": "#8a4600", "Block": "#a32435"}[data["eligibility"]],
                action=NEXT[data["eligibility"]][k], heading=("Evidence", "판단 근거")[k],
                scope=INTEGRITY_SCOPE[data["integrity"]][k],
                note=("E = evidence. F = file. L = line. Only Observed refers to a reported run.",
                      "E는 근거, F는 파일, L은 행 번호입니다. 실제 관찰만 실행 결과를 나타냅니다.")[k],
                limit=("This tool does not prove authorization, independently verify observations or guarantee review integrity.",
                       "이 도구는 관찰 결과를 독립적으로 검증하지 않습니다. 사용자 승인을 증명하거나 검수 무결성을 보장하지 않습니다.")[k])


def html(s):
    axes = "".join(f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in s["axes"])
    cards = []
    for eid, ref, finding, status, route, question, explanation in s["rows"]:
        flow = f"<strong>{' → '.join(route)}</strong>" if route else ""
        cards.append(f"<article><code>{eid} {ref}</code><h3>{finding}</h3>{flow}"
                     f"<p><b>{status}</b> · {explanation}</p><p>{question}</p></article>")
    return f"""<!doctype html>
<html lang="{s['lang']}"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{s['title']} | Peter the Tailor</title>
<style>
body{{margin:0;background:#faf6f0;color:#0e203a;font:1rem/1.55 system-ui,sans-serif}}
main{{max-width:46rem;margin:auto;padding:5vw}}header{{border-top:5px solid #fb580c;padding-top:1rem}}
h1{{font-size:2.5rem;margin:.5em 0}}dl{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));background:#0e203a;color:white;padding:1.2rem;gap:1rem;overflow-wrap:anywhere}}
@media (min-width:48rem){{dl{{grid-template-columns:repeat(4,minmax(0,1fr))}}}}
dt{{color:#bfd2e6}}dd{{font-size:1.15rem;font-weight:bold;margin:0}}
article{{background:white;padding:1.3rem;margin:1rem 0;break-inside:avoid;border-left:3px solid #adc2cd}}
code{{float:right;color:#375675}}h3,p{{margin:0 0 .5em}}b,strong{{color:#08624e}}
header p{{color:{s['color']};font-weight:bold}}footer{{color:#375675}}
@media print{{dl,dt,body{{background:white;color:#0e203a}}main{{padding:0}}}}
</style></head><body><main><header>Peter the Tailor &nbsp; / &nbsp; {s['tag']}
<h1>{s['title']}</h1><dl>{axes}</dl><p>{s['action']}</p></header><p>{s['scope']}</p>
<h2>{s['heading']}</h2>{''.join(cards)}<footer><p>{s['note']}</p><p>{s['limit']}</p></footer></main></body></html>""".encode()


def diagram_layout(s):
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
    for i, (eid, ref, finding, status, route, question, _) in enumerate(s["rows"]):
        y = 284 + i*78
        box(36, y, 523, 70, "#ffffff")
        box(36, y, 3, 70, teal if route else light)
        label(52, y+24, f"{eid} {ref}", 10, light)
        label(169, y+24, finding, 12, navy, True)
        label(467, y+24, status, 11, teal, True)
        if route:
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


def diagram_svg(s, items):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 595 842" width="100%" '
             f'lang="{s["lang"]}" font-family="Arial, Malgun Gothic, sans-serif"><title>{s["title"]}</title>']
    for kind, x, y, a, b, color, *rest in items:
        if kind == "box":
            parts.append(f'<rect x="{x}" y="{y}" width="{a}" height="{b}" fill="{color}"/>')
        else:
            weight = 700 if rest[0] else 400
            parts.append(f'<text x="{x}" y="{y}" font-size="{b}" font-weight="{weight}" fill="{color}">{escape(a)}</text>')
    return ("\n".join(parts) + "\n</svg>").encode()


def render(raw, fmt, *, target, expect, with_notes=False):
    require(fmt in FORMATS)
    deep = fmt == "md"
    data = parse(raw, with_notes, deep)
    file_count = verify_references(data, target, expect)
    s = summary(data, fmt == "diagram")
    handoff = deep and "handoff" in data.get("notes", {})
    s["scores"] = ratings(data, s, handoff)
    if deep:
        if not with_notes or not {"details", "handoff"}.intersection(data["notes"]):
            raise Stop("deep_notes_required")
        template = helper("deep_report")
        if handoff:
            template.validate(data, file_count, require, check_note, requires_resolution)
            return template.handoff(data, s, file_count, CRITERIA)
        return template.markdown(data, s)
    if with_notes:
        s["advice"] = advice_lines(data["notes"]["advice"])
    if fmt in ("diagram", "html"):
        if with_notes:
            raise Stop("notes_unsupported")
        if fmt == "html":
            return html(s)
        if not any(row[4] for row in s["rows"]):
            raise Stop("no_reported_routes")
        return diagram_svg(s, diagram_layout(s))
    k = int(s["lang"] == "ko")
    s["subject"] = (f"Skill ({file_count} file{'s' if file_count != 1 else ''})", f"스킬 파일 {file_count}개")[k]
    s["notes"] = data.get("notes", {})
    if not with_notes:
        s["advice"] = advice_lines(recommendation(data, k))
    s["color"] = {"Eligible": "#31594b", "Hold": "#a0452d", "Block": "#902e2e"}[data["eligibility"]]
    template = helper("atelier")
    items = template.form(s)
    try:
        if fmt in ("pdf", "png") and not sys.flags.no_site:
            try:
                import pymupdf as pdf
            except (ImportError, OSError):
                pass
            else:
                return template.document(items, fmt, pdf)
        if fmt == "pdf":
            raise Stop("trusted_pymupdf_required")
        outlines = helper("sheet_type")
        sheet = helper("sheet_render")
        faces = tuple(outlines.Face(font) for font in template.typefaces())

        def lettering(*args):
            return outlines.lettering(faces, *args)

        return sheet.svg(s, items, lettering) if fmt == "svg" else sheet.png(items, lettering)
    except template.FontError:
        raise Stop("bundled_font_missing_or_invalid") from None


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
    parser.add_argument("--with-notes", action="store_true", help="Accept redacted reviewer prose")
    try:
        args = parser.parse_args()
        limit = input_limit(args.with_notes, args.format == "md")
        content = render(sys.stdin.buffer.read(limit + 1), args.format, target=args.target, expect=args.expect,
                         with_notes=args.with_notes)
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
