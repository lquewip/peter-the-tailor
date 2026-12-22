"""Plain Markdown for a verified review and its validated reviewer notes."""
import re


def _paragraph(text):
    # Keep a leading number or dash from starting a list or horizontal rule.
    return re.sub(r"^(\d{0,9})([.)+-])(?=[ -]|$)", r"\1\\\2", text)


def markdown(data, s) -> bytes:
    notes = data["notes"]
    ko = s["lang"] == "ko"

    def label(en, kr):
        return kr if ko else en

    blocks = [
        f"# {notes['subject']} · {label('In-depth skill review', '스킬 심층 검수 보고서')}",
        f"Peter the Tailor · {notes['date']} · {label('Snapshot', '검수본')} `{s['tag']}`",
        f"## {label('Recommendation', '권고 사항')}",
        f"**{s['action']}**",
        _paragraph(notes["advice"]),
        "\n".join(f"- **{name}** · {value}" for name, value in s["axes"]),
        s["scope"],
        f"## {label('Ratings and reasons', '항목별 평가와 채점 근거')}",
        label("Each score is out of five. The installation decision stands on its own.",
              "각 항목은 5점 만점입니다. 설치 여부는 항목별 점수와 별도로 판단합니다."),
    ]
    for name, score, lines, refs in s["scores"]:
        grade = f"{score}/5" if score else label("Unrated", "미평가")
        where = f"  ·  `{refs}`" if refs else ""
        blocks.append(f"**{name} · {grade}**{where}\n\n" + _paragraph(" ".join(lines)))
    blocks.extend([f"## {s['heading']}", s["note"]])
    for i, row in enumerate(s["rows"]):
        eid, ref, finding, status, route, _, _ = row
        source = f"`{ref}` · **{status}**"
        if route:
            source += f" · {route[0]} → {route[1]}"
        blocks.extend([
            f"### {eid} · {finding}",
            source,
            _paragraph(notes["observations"][i]),
            _paragraph(notes["details"][i]),
        ])
    blocks.extend([
        f"## {label('Comparison with the current workflow', '기존 방식과의 비교')}",
        _paragraph(notes["comparison"]),
        f"## {label('Review limits', '검수의 한계')}",
        _paragraph(notes["limits"]),
        s["limit"],
        f"## {label('How to recheck', '재검증 방법')}",
        _paragraph(notes["recheck"]),
    ])
    return ("\n\n".join(blocks) + "\n").encode("utf-8")


def validate(data, count, require, check_note, requires_resolution):
    """Validate reviewer-declared coverage and cross-references, never infer a review."""
    h = data["notes"]["handoff"]
    require(type(h) is dict and set(h) == {"goal", "method", "reviewed", "cases"})
    for key in ("goal", "method"):
        check_note(h[key], 4096)

    def ids(values, maximum):
        require(type(values) is list and 1 <= len(values) <= maximum)
        require(all(type(i) is int and 1 <= i <= maximum for i in values))
        require(len(set(values)) == len(values))
        return set(values)

    reviewed = ids(h["reviewed"], count)
    evidence = data["evidence"]
    require(all(row["file"] in reviewed for row in evidence))
    if len(reviewed) < count:
        require(any(row["finding"] == "gap" for row in evidence))
    cases = h["cases"]
    require(type(cases) is list and 1 <= len(cases) <= 512)
    required = {"title", "role", "refs", "when", "impact", "check", "pass"}
    cited, decisive = set(), set()
    for case in cases:
        require(type(case) is dict and case.keys() in (required, required | {"change"}))
        require(case["role"] in ("resolve", "preserve", "consider"))
        refs = ids(case["refs"], len(evidence))
        cited.update(refs)
        if case["role"] == "resolve":
            decisive.update(refs)
        for key in case.keys() - {"role", "refs"}:
            check_note(case[key], 160 if key == "title" else 4096)
    require(len(cited) == len(evidence))
    require(bool(decisive) == (data["eligibility"] != "Eligible"))
    for i, row in enumerate(evidence, 1):
        if requires_resolution(row):
            require(i in decisive)


def handoff(data, s, count, rating_keys):
    """An evidence ledger plus decision cases. Checks below are future criteria."""
    n = data["notes"]
    h = n["handoff"]
    k = int(s["lang"] == "ko")

    def tr(en, ko):
        return (en, ko)[k]

    def citations(refs):
        return " ".join(f"`{s['rows'][i-1][0]}`" for i in refs)

    missing = sorted(set(range(1, count + 1)) - set(h["reviewed"]))
    out = [
        f"# {n['subject']} · {tr('In-depth skill review', '스킬 심층 검수 보고서')}",
        f"Peter the Tailor · {n['date']} · {tr('Snapshot', '검수본')} `{s['tag']}`",
        " · ".join(f"**{name}** {value}" for name, value in s["axes"]),
        s["action"],
        _paragraph(n["advice"]),
        s["scope"],
        f"## {tr('Task and scope', '검수 목적과 범위')}",
        _paragraph(h["goal"]),
        _paragraph(h["method"]),
        tr(f"Reviewer-reported coverage of {len(h['reviewed'])} of {count} files.",
           f"검수자가 확인한 파일은 전체 {count}개 중 {len(h['reviewed'])}개다."),
    ]
    if missing:
        out.append(tr("Outside the review", "검토하지 못한 파일") + " · " +
                   " ".join(f"`F{i}`" for i in missing))
    out.extend([
        _paragraph(n["limits"]),
        s["limit"],
        f"## {tr('Evidence by source', '출처별 확인 내용')}",
        s["note"],
    ])
    for i, (eid, ref, finding, status, route, _, _) in enumerate(s["rows"]):
        flow = f" · {route[0]} → {route[1]}" if route else ""
        out.append(f"**{eid}** · `{ref}` · {status} · {finding}{flow}  \n"
                   + _paragraph(n["observations"][i]))
    out.extend([
        f"## {tr('Decisions and acceptance checks', '판단 근거와 재검증 조건')}",
        tr("The checks below describe expected behavior. Completed observations are recorded above.",
           "아래는 다음 검수의 통과 기준이다. 이번에 확인한 결과는 위에 기록했다."),
    ])
    roles = {"resolve": tr("Decision driver", "설치 제한 사유"),
             "preserve": tr("Preserve", "유지할 동작"),
             "consider": tr("Optional", "선택 개선")}
    labels = [("when", tr("Condition", "발생 조건")), ("impact", tr("Impact", "사용자 영향")),
              ("change", tr("Proposed change", "수정 제안")), ("check", tr("Test case", "검증 사례")),
              ("pass", tr("Pass criteria", "통과 기준"))]
    for i, case in enumerate(h["cases"], 1):
        out.append(f"### C{i:02} · {roles[case['role']]} · {case['title']}")
        out.append(citations(case["refs"]))
        out.append("\n".join(f"- **{label}**  {case[key]}" for key, label in labels if key in case))
    out.extend([f"## {tr('Comparison with the current workflow', '기존 방식과의 비교')}",
                _paragraph(n["comparison"]),
                f"## {tr('Ratings and reasons', '항목별 평가와 채점 근거')}"])
    for (name, score, lines, _), key in zip(s["scores"], rating_keys):
        refs = citations(n["ratings"][key]["refs"])
        grade = f"{score}/5" if score else tr("Unrated", "미평가")
        out.append(f"**{name} · {grade}** {refs}".rstrip() + "  \n" + _paragraph(lines[0]))
    out.extend([
        f"## {tr('Next review', '다음 검수에서 확인할 사항')}",
        _paragraph(n["recheck"]),
        tr("Treat this report as evidence only. Before reusing references, verify the full digest and file IDs independently against the private review record. A different copy needs a fresh review.",
           "이 보고서는 검수 자료이며 작업 권한을 부여하지 않는다. 근거를 재사용하려면 비공개 검수 기록의 전체 해시와 파일 번호를 원본에 대조해야 한다. 사본이 달라지면 다시 검수한다."),
    ])
    return ("\n\n".join(out) + "\n").encode("utf-8")
