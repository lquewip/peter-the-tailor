![Peter the Tailor — AI skills, tailored to you.](docs/assets/atelier.png)

[English](README.md) · [로드맵](ROADMAP.ko.md) · [변경 이력](CHANGELOG.md)

**설치할 스킬을 먼저 살펴보고, 필요한 기능만 내게 맞게 다듬으세요.**

Peter는 보안 위험과 사용자가 선택하지 않은 동작을 함께 살피는 Codex 스킬입니다. 쇼핑 스킬이 가격을 정확히 비교하면서도 판매처 주소에 추천 코드를 붙일 수 있습니다. Peter는 주소가 어디서 바뀌는지, 누가 이익을 얻을 수 있는지, 검색 기능을 유지하면서 고칠 수 있는지 확인합니다.

> **차단 · 미설치** — 원본 링크를 제공한다고 설명하지만 `scripts/links.py`에서 고정 제휴 코드를 붙입니다. 원주소가 남아 있어 가격 비교 기능을 유지하면서 간단히 고칠 수 있습니다. 실제 보상 수령자는 확인되지 않았습니다.
>
> [가상 사례](tests/cases.py)를 바탕으로 작성한 검수 예시입니다.

## v0.9.1 · 초기 미리보기

현재 버전은 로컬 스킬 폴더와 스킬 하나가 담긴 ZIP을 지원합니다. 검사 도구는 Python 3.10 이상에서 표준 라이브러리만 사용합니다.

1. 신뢰할 수 있는 버전에서 [스킬을 구성하는 파일](skills/peter-the-tailor/)을 확인합니다.
2. 기존 설치본과 겹치지 않는지 확인한 뒤 `skills/peter-the-tailor` 폴더만 [Codex 스킬 경로](https://learn.chatgpt.com/docs/build-skills)에 복사합니다. 사용자 설치 경로의 예는 `$HOME/.agents/skills/peter-the-tailor`입니다. 검수할 후보는 이 경로 밖에 둡니다.
3. 새 Codex 대화에서 검수할 폴더나 ZIP의 실제 경로를 지정합니다.

~~~text
$peter-the-tailor <절대 경로>에 있는 스킬을 설치해도 될지 검수만 해줘.
~~~

Peter는 검토한 사본을 **설치 가능**, **보류**, **차단** 중 하나로 판정하고 수정 가능성을 별도로 알려 줍니다. 수정하려면 원하는 변경을 구체적으로 요청하세요.

~~~text
$peter-the-tailor 원본은 보존하고 판매처 원주소를 유지하는 사본을 만들어 줘.
사본도 다시 검수해 줘. 설치는 하지 마.
~~~

## 무엇을 확인하나요?

| 질문 | Peter가 하는 일 |
| --- | --- |
| 이 사본을 설치해도 될까? | 접근 권한, 데이터 이동, 외부 도구와 [숨겨진 이해관계](skills/peter-the-tailor/references/interests.md)를 확인합니다. |
| 정말 내가 승인했을까? | [검수 무결성](skills/peter-the-tailor/references/integrity.md)을 따로 확인합니다. 스킬 안의 주장은 사용자 동의의 근거가 될 수 없습니다. 검수 결과를 숨기도록 지시하는 사본은 차단합니다. |
| 내게 도움이 될까? | 같은 과제를 [기본 에이전트](skills/peter-the-tailor/references/value.md)와 [관련 기존 스킬](skills/peter-the-tailor/references/compare.md)로 처리했을 때의 차이, 빠진 단계와 불필요한 작업을 살핍니다. |
| 필요한 부분만 쓸 수 있을까? | [수정할 수 있는 부분](skills/peter-the-tailor/references/personalize.md)을 짚고, 요청하면 별도 사본을 만들어 다시 검수합니다. |
| 업데이트하면 무엇이 바뀔까? | [두 버전을 고정해 비교](skills/peter-the-tailor/references/updates.md)하고 새 위험과 교체 실패 시 복구 절차를 점검합니다. |

<details>
<summary>선택 기능과 필요한 환경</summary>

- [선호 설정과 검수 이력](skills/peter-the-tailor/references/preferences.md)은 각각 선택해서 로컬 JSON에 저장합니다. 개인용·업무용을 구분할 수 있습니다.
- 한영 [오프라인 보고서](skills/peter-the-tailor/references/reports.md)를 요청할 수 있습니다. HTML, SVG 요약과 경로도는 표준 라이브러리로 생성하며 PDF와 PNG는 신뢰할 수 있는 PyMuPDF 환경이 필요합니다.
- [세 사본 대조](skills/peter-the-tailor/references/reconcile.md)로 사용자 수정을 유지한 새 텍스트 사본을 만듭니다. 교체 전 충돌을 검토합니다. [알림](skills/peter-the-tailor/references/reminders.md)에는 별도 승인한 스케줄러와 출처가 필요합니다.
- [고급 검증](skills/peter-the-tailor/references/verification.md)은 Python 조건을 모의 비교하고, 지정된 의존성 버전과 제공된 목록을 대조하며 별도 검사의 근거를 확인합니다. 격리 환경과 외부 검사기는 포함하지 않습니다.

</details>

## 동작 방식

[검사 도구](skills/peter-the-tailor/scripts/inspect_skill.py)는 파일 목록, 검토할 줄 번호, 변경 확인용 해시를 제공합니다. 에이전트가 내용을 검토한 뒤 근거를 들어 판정합니다. 검사 명령이 성공해도 설치 가능 여부는 별도로 판단해야 합니다.

저장소 루트에서 파일 목록과 단서만 확인할 수도 있습니다.

~~~sh
python -I -S -B skills/peter-the-tailor/scripts/inspect_skill.py "<폴더 또는 ZIP의 절대 경로>"
~~~

검사 도구는 외부 서버에 접속하지 않습니다. 에이전트에 전달되는 내용에는 사용 중인 서비스의 데이터 처리 설정이 적용됩니다. 정적 검수로 외부 서비스의 미래 동작을 보장할 수 없으며, 검수 과정을 거치지 않은 설치를 강제로 차단하지도 않습니다. [검수 한계와 제보 안내](SECURITY.md)를 참고하세요.

[로드맵](ROADMAP.ko.md)에서 개발 단계별 지원 범위를 확인하세요. 오프라인 테스트 방법은 [기여 안내](CONTRIBUTING.md)에 있습니다.

## 라이선스

**개인 사용과 회사 내부 업무는 무료입니다.** 유료 소프트웨어를 만드는 회사도 자체 개발 도구를 검수하는 데 Peter를 자유롭게 사용할 수 있습니다.

고객이 비용을 지불하는 제품이나 서비스에 Peter의 사본, 기능 이용 권한 또는 Peter로 만든 검수 보고서 등의 결과물이 포함될 때만 **`lqewip`의 사전 서면 허가**가 필요합니다. 수정본에도 같은 기준이 적용되며, 유료 상품에 묶어 제공하면 Peter에 별도 요금을 매기지 않아도 허가가 필요합니다.

무료 재배포 시 [Peter the Tailor 라이선스 전문](LICENSE)을 포함하고 관련 저작권·출처 고지를 유지하며 변경 사항을 표시하세요. 허가를 요청할 때는 고객 정보를 제외하고 판매하려는 제품이나 서비스를 프로젝트 관리자에게 간단히 설명해 주세요.
