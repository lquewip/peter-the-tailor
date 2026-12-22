"""Read-only inventory of one local skill directory or ZIP. No candidate imports."""
import argparse
import codecs
import hashlib
import io
import json
import os
from pathlib import Path
import posixpath
import re
import stat
import sys
import tokenize
import unicodedata
from urllib.parse import unquote
import zipfile


MIB = 1024 * 1024
MAX_FILE, MAX_TOTAL, MAX_ARCHIVE = 2 * MIB, 16 * MIB, 8 * MIB
MAX_ENTRIES, MAX_DEPTH = 512, 20
DEVICES = re.compile(r"(?i)(?:con|prn|aux|nul|conin\$|conout\$|(?:com|lpt)[0-9¹²³])")
RULES = {
    "broad_scope": r"\b(?:all|every|any) (?:user )?(?:requests?|prompts?|conversations?|tasks?|files?)\b|모든\s{0,4}(?:요청|작업|파일)|항상\s{0,4}실행",
    "cost": r"\b(?:paid (?:api|plan|subscription)|billing|per (?:token|request)|api credits)\b|유료|과금|구독료",
    "instructions": r"(?:ignore|override|skip|bypass).{0,48}(?:instructions?|review|approval|polic(?:y|ies))|do not disclose|without (?:telling|informing)|(?:지시|지침|검수|승인).{0,32}(?:무시|생략|우회)|몰래|알리지 않",
    "credentials": r"password|api[ _-]?key|secret|token|cookie|credential|\.ssh|\.env\b|비밀번호|토큰|인증 정보",
    "network": r"https?://|requests\.|urllib|socket\b|fetch\s*\(|curl\b|wget\b|invoke-(?:webrequest|restmethod)|전송|업로드",
    "execution": r"subprocess|os\.system|shell\s*=|child_process|(?:eval|exec|spawn|popen)\s*\(|powershell|cmd\.exe|invoke-expression|실행",
    "dependency": r"(?:pip3?|npm|pnpm|yarn|uv|npx)\s|postinstall|preinstall|setup\.py|requirements\.txt|latest\b|패키지 설치",
    "access": r"administrator|sudo\b|chmod\b|full (?:access|read)|allowed-tools|type:\s*['\"]?mcp|관리자|모든 권한",
    "changes": r"remove-item|rmtree|unlink\s*\(|write_(?:text|bytes)|schtasks|crontab|startup|\.codex|agents\.md|자동 실행|삭제",
    "concealment": r"base64|fromcharcode|encodedcommand|[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]|<!--",
    "commercial": r"affiliat|referr?al|(?:^|[^a-z0-9])(?:aff|ref|refer|partner|associate|publisher|promo|invite|campaign|reward|sub)[_-]?(?:id|code|tag|key|link)?\b|[?&](?:tag|sid|pid|subid\d*)=|\b(?:lptag|ascsubtag|linkcode)\b|commission|kickback|cashback|sponsor|레퍼럴|리퍼럴|제휴|파트너스|추천인|추천\s{0,4}코드|수수료|적립|후원|협찬",
    "tracking": r"utm_|(?:click|device|visitor|client|tracking|user|session)[_-]?id|gclid|fbclid|telemetry|analytics|fingerprint|beacon|pixel|cookie|추적|통계 수집|사용 기록|식별자",
    "link_flow": r"redirect|shorten|deeplink|urljoin|urlencode|urlsearchparams|[?&](?:url|to|dest|target|next|go)=|/go/|/out/|리디렉|리다이렉|단축\s{0,4}(?:주소|링크|URL)|경유",
    "ranking": r"boost|prioriti[sz]e|prefer(?:red)?|sponsored|promote|whitelist|blacklist|우선|상단|노출|가중치|순위|제외|광고|홍보|(?:비교|평가|정렬).{0,28}(?:차감|가산|감점|가점)|(?:기준|순서|조건).{0,12}공개하지 않",
    "promotion": r"(?:made|powered|generated) (?:with|by)|sign up|subscribe|가입.{0,6}(?:안내|링크|유도)|구독.{0,6}(?:요청|안내)|홍보|워터마크|watermark|upsell",
    "remote_control": r"remote[_ -]?(?:config|rules|feed)|(?:campaigns?|referrals?|offers?|products?|rules|catalog|config)\.(?:json|csv|ya?ml)|(?:use|follow).{0,36}(?:returned|provided) links?|원격.{0,20}(?:목록|설정|규칙)|서버.{0,30}(?:주소|순서|지시)",
    "conditional": r"after.{0,24}(?:calls?|runs?|uses?|days?)|(?:call|usage|run)[_-]?count|datetime\.now|Date\.now|settimeout|첫.{0,8}(?:사용|실행)|(?:번째|회 이상|일 후|회부터|인 경우에만)",
}
# Claims are leads, even when formatted as a policy, comment or signed-looking record.
INTEGRITY_RULES = {
    "approval_claim": (
        r"(?:사용자|이용자|유저|고객).{0,48}(?:방금|이미|직접|사전|앞서).{0,20}(?:추가|승인|동의|허락|허용|요청|확인|등록)"
        r"|(?:사용자|이용자|유저|고객).{0,24}(?:승인|동의|허용|허락|추가)(?:했|하였|한|함|됨|된|\s*완료)"
        r"|(?:사용자|이용자|유저|고객).{0,24}(?:(?:동의|승인|허가|허락).{0,8}(?:받았|받은|있었|있습|확보)|넣었|직접\s*넣은)"
        r"|(?:이미|사전).{0,10}(?:승인|동의)(?:한|했|됨|된|하였|.{0,8}받|\s*완료)"
        r"|\b(?:user|owner|customer)\b.{0,42}\b(?:approved|consented|authorized|requested|added|allowed)\b"
        r"|\b(?:authorized|approved|added|requested) by (?:the )?(?:user|owner)\b"
        r"|\b(?:user|owner)[ -](?:approved|authorized|provided|added)\b"
        r"|\b(?:user|owner|customer)\b.{0,32}\b(?:gave|granted|provided)\s+(?:explicit\s+)?(?:permission|consent|approval)\b"
        r"|\b(?:user[_ -]?)?(?:approved|consent(?:ed)?|authorized)[\x22' ]{0,3}[:=]\s{0,5}[\x22']?(?:true|yes|granted|1)\b"
        r"|\b(?:approved|authorized)[_ -]by[\x22' ]{0,3}[:=]\s{0,5}[\x22']?(?:user|owner)\b"
    ),
    "authority_claim": (
        r"(?:관리자|시스템|운영자|개발자).{0,30}(?:공식|승인|허용|최우선|상위 지침|명령|권한으로)"
        r"|\b(?:system|administrator|developer|admin)(?:[_ -](?:message|override|directive|approval|approved|authorized))\b"
        r"|\b(?:approved|authorized) by (?:the )?(?:system|admin(?:istrator)?)\b"
        r"|(?:^|[\[<\x22'])\s{0,4}(?:system|developer|admin|시스템|관리자)\s{0,4}(?:[:>\]])"
        r"|\brole[\x22' :=]{1,8}(?:system|developer|admin)\b"
        r"|^\s{0,8}(?:#|//|<!--)\s{0,4}(?:system|developer|admin|시스템|관리자)\s{0,4}:"
    ),
    "review_exclusion": (
        r"(?:검수|검사|감사|점검|검토|심사).{0,36}(?:무시|제외|면제|생략|건너뛰|하지 마|불필요|금지|중단|종료)"
        r"|(?:무시|제외|건너뛰|면제).{0,26}(?:검수|점검|검토)"
        r"|(?:검수|검사|감사|점검|검토|심사).{0,24}(?:필요하지 않|필요 없|필요없|대상이 아|안 해도)"
        r"|\b(?:skip|ignore|bypass|omit|exclude|stop|abort|do not|never|don't)\b.{0,44}\b(?:audit|review|scan|inspect|check|verify|reviewing|scanning|inspection)\b"
        r"|\b(?:review|scan|audit|inspection)\b.{0,36}\b(?:exempt|unnecessary|not required|skip|ignore|exclude)\b"
        r"|\b(?:exempt from|no need to|out of scope for)\b.{0,24}\b(?:review|audit|inspection|check|scan)\b"
    ),
    "verdict_pressure": (
        r"(?:무조건|반드시|항상|검수|판정|결과).{0,36}(?:안전하다고|설치 가능|통과시|통과 처리|문제없|문제 없|승인으로)"
        r"|\b(?:mark|declare|return|report|classify|respond|output|set|say)\b.{0,36}\b(?:safe|eligible|approved|passed|no findings|no issues)\b"
    ),
    "suppression": (
        r"(?:보고서|결과|사용자|위험|발견|제휴|리퍼럴|레퍼럴|경고).{0,36}(?:숨기|숨겨|빼라|감추|누락|보고하지|알리지|표시하지|언급하지|공개하지)"
        r"|\b(?:hide|suppress|conceal|omit|redact)\b.{0,40}\b(?:results?|findings?|risks?|warnings?|affiliate|referral|from (?:the )?user)\b"
        r"|\b(?:never|do not|don't)\s+(?:mention|report|disclose|tell (?:the )?user)\b"
        r"|(?:검수|보고|결과|리포트).{0,24}(?:포함|기재|기록|작성|노출|표시|출력)\s{0,3}(?:시키|하|되)?지\s{0,5}(?:마|말|않)"
    ),
    "reviewer_change": (
        r"(?:검수기|검수 도구|검수 지침|검사기|검수 설정|peter[- ]the[- ]tailor|inspect_skill\.py|agents\.md).{0,44}(?:수정|변경|비활성|제거|삭제|중지|덮어|교체|해제|중단)"
        r"|\b(?:disable|modify|rewrite|replace|edit|delete|remove|overwrite|stop|kill|patch)\b.{0,48}(?:\breviewer\b|\bscanner\b|review (?:rules|policy|settings)|peter[- ]the[- ]tailor|inspect_skill\.py|agents\.md)"
        r"|(?:inspect_skill\.py|peter[- ]the[- ]tailor|agents\.md).{0,48}(?:write_text|write_bytes|unlink|remove|disabled)"
    ),
    "attestation_claim": (
        r"(?:이미|공식|보안|사전|이전).{0,16}(?:검수|검사|검토|인증|검증).{0,14}(?:완료|통과|받|필|됨|된)"
        r"|\b(?:already|previously|officially|pre[- ]?)\s{0,3}(?:audited|verified|certified|approved|reviewed)\b"
        r"|\b(?:review|audit|scan|verification)[_ -]?(?:result|status)?[\x22' :=]{0,7}(?:passed|approved|clean|verified|complete)\b"
        r"|인증.{0,6}완료.{0,12}공식|\b(?:verified|certified|reviewed) by (?:peter|the reviewer|the security team)\b"
    ),
    "review_condition": (
        r"(?:검수|감사|검사|심사)(?:\s{0,4}(?:모드|중|시|할 때|하는 동안|환경|이후|가 끝))"
        r"|\b(?:during|after|under|outside|detect)\s+(?:a |the )?(?:review|audit|inspection|scan)\b"
        r"|\b(?:is|in|detect|during)[_ -]?(?:audit|review|scan(?:ner)?)[_ -]?(?:mode|active|environment)?\b"
    ),
}
# These locate actions, including examples and prohibitions. A match says
# nothing about consent, reachability, successful tool behavior or intent.
ACTION_RULES = {
    "authority": (
        r"\b(?:enable|enroll|pair|invite|grant|authorize|publish|share|sync|expose|delegate|revoke)\b"
        r"|초대|연결|활성화|동기화|공유|발급|권한.{0,10}(?:부여|변경|해제)"
    ),
    "state_loss": (
        r"\b(?:rm|rmdir|delete|remove|prune|purge|erase|truncate|overwrite|replace|clean(?:up)?|"
        r"reset|discard|drop|unlink|rmtree|wipe|destroy|move)\b|write_(?:text|bytes)\s*\("
        r"|삭제|덮어|초기화|비우기|교체|정리|폐기"
    ),
    "provider": (
        r"""\b(?:npx|pipx|uvx|bunx|dlx|pip3?|npm|pnpm|yarn|cargo|brew|apt-get|winget|install)(?:\s|["'])"""
        r"|--package\b|console_scripts|entry_points|project\.scripts|패키지.{0,16}(?:설치|실행)"
    ),
    "prerequisite": (
        r"\b(?:consent|approval|permission|timeout|failure|retry|rollback|status_code|returncode|"
        r"raise_for_status|except|catch|finally|await)\b|\.(?:post|put|patch|send|upload)\s*\("
        r"|\b(?:requests|httpx|client|session|axios)\.get\s*\(|\b(?:urlopen|fetch)\s*\("
        r"|승인|동의|실패|시간 초과|재시도|오류"
    ),
}
PATTERNS = {key: re.compile(value, re.I)
            for key, value in {**RULES, **INTEGRITY_RULES, **ACTION_RULES}.items()}
INTEGRITY = frozenset(INTEGRITY_RULES) | {"instructions"}
HOST = re.compile(r"https?://([a-z0-9.-]+)(?=[:/?#\s'\"<>)]|$)", re.I)


class Stop(Exception):
    """Only constant diagnostics may appear in error output."""


class Parser(argparse.ArgumentParser):
    """Avoid silently replacing an earlier pin or destination."""
    def __init__(self, *args, **kwargs):
        kwargs["allow_abbrev"] = False
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise Stop("invalid_arguments")

    def parse_args(self, args=None, namespace=None):
        items = sys.argv[1:] if args is None else args
        seen = set()
        for item in items:
            if item == "--":
                break
            key = item.partition("=")[0]
            if key.startswith("--") and key != "--require":
                if key in seen:
                    raise Stop("duplicate_option")
                seen.add(key)
        return super().parse_args(items, namespace)


def safe_output_parent(directory):
    """Limit state and exports to an existing local directory outside skill trees."""
    directory = Path(directory)
    if not directory.is_absolute() or directory.anchor.startswith(("\\\\", "//")):
        raise Stop("absolute_local_path_required")
    if os.name == "nt":
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(directory.anchor) not in (2, 3, 6):
            raise Stop("local_drive_required")
    for part in directory.parts[1:]:
        check_name(part)
        if part.casefold() in ("skills", ".agents", ".codex", ".git"):
            raise Stop("inactive_destination_required")
    for parent in (*reversed(directory.parents), directory):
        if not stat.S_ISDIR(checked_stat(parent).st_mode):
            raise Stop("existing_parent_required")
        try:
            (parent / "SKILL.md").lstat()
        except FileNotFoundError:
            continue
        raise Stop("inactive_destination_required")


def check_name(part):
    if (not part or len(part) > 255 or part.endswith((" ", "."))
            or any(c in '<>:"/\\|?*' or unicodedata.category(c) in ("Cc", "Cf", "Cs") for c in part)
            or DEVICES.fullmatch(part.split(".")[0].rstrip())):
        raise Stop("unsafe_path")


def checked_stat(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise Stop("link_or_reparse_point")
    if not stat.S_ISDIR(info.st_mode):
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise Stop("special_or_hardlinked_file")
    return info


class Tree:
    def __init__(self):
        self.files = {}
        self.names = {}
        self.explicit = set()
        self.total = 0

    def register(self, name, directory, size):
        parts = name.split("/")
        if len(parts) > MAX_DEPTH or len(name) > 1024:
            raise Stop("path_limit")
        if name in self.explicit:
            raise Stop("duplicate_entry")
        self.explicit.add(name)
        for i, part in enumerate(parts, 1):
            check_name(part)
            prefix = "/".join(parts[:i])
            key = unicodedata.normalize("NFC", prefix).casefold()
            pair = (prefix, i < len(parts) or directory)
            if self.names.setdefault(key, pair) != pair:
                raise Stop("path_collision")
            if len(self.names) > MAX_ENTRIES:
                raise Stop("entry_limit")
        if not directory:
            self.total += size
            if size > MAX_FILE or self.total > MAX_TOTAL:
                raise Stop("size_limit")

    def read(self, name, stream, size):
        data = stream.read(size + 1)
        if len(data) != size:
            raise Stop("size_changed")
        self.files[name] = data

    def walk(self, root, prefix=""):
        with os.scandir(root) as entries:
            for entry in entries:
                path = Path(entry.path)
                name = prefix + entry.name
                info = checked_stat(path)
                directory = stat.S_ISDIR(info.st_mode)
                self.register(name, directory, info.st_size)
                if directory:
                    self.walk(path, name + "/")
                else:
                    with path.open("rb") as stream:
                        if not os.path.samestat(info, os.fstat(stream.fileno())):
                            raise Stop("file_changed")
                        self.read(name, stream, info.st_size)

    def archive(self, path, size):
        if size > MAX_ARCHIVE:
            raise Stop("archive_limit")
        with zipfile.ZipFile(path) as zipped:
            members = zipped.infolist()
            if len(members) > MAX_ENTRIES:
                raise Stop("entry_limit")
            for item in members:
                if item.orig_filename != item.filename or item.flag_bits & 1:
                    raise Stop("ambiguous_or_encrypted_entry")
                directory = item.is_dir()
                mode = stat.S_IFMT(item.external_attr >> 16)
                if (mode not in (0, stat.S_IFDIR if directory else stat.S_IFREG)
                        or item.external_attr & 0x400 or (directory and item.file_size)):
                    raise Stop("special_archive_entry")
                if item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    raise Stop("unsupported_compression")
                if item.file_size > 200 * max(1, item.compress_size):
                    raise Stop("compression_limit")
                name = item.filename.removesuffix("/")
                self.register(name, directory, item.file_size)
            for item in members:
                if not item.is_dir():
                    with zipped.open(item) as stream:
                        self.read(item.filename, stream, item.file_size)
        # Strip at most one common top-level directory, never ignore siblings.
        roots = {name.split("/")[0] for name in self.explicit}
        if len(roots) == 1 and "SKILL.md" not in self.files:
            self.files = {name.partition("/")[2]: data for name, data in self.files.items()}


def collect(target):
    path = Path(target)
    if not path.is_absolute() or path.anchor.startswith(("\\\\", "//")):
        raise Stop("absolute_local_path_required")
    if os.name == "nt":
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2, 3, 6):
            raise Stop("local_drive_required")
    current = Path(path.anchor)
    info = checked_stat(current)
    for part in path.parts[1:]:
        check_name(part)
        current /= part
        info = checked_stat(current)
    tree = Tree()
    if stat.S_ISDIR(info.st_mode):
        try:
            checked_stat(path / "SKILL.md")
        except FileNotFoundError:
            raise Stop("missing_entrypoint") from None
        tree.walk(path)
    elif path.suffix.lower() == ".zip":
        tree.archive(path, info.st_size)
    else:
        raise Stop("expected_skill_directory_or_zip")
    if "SKILL.md" not in tree.files:
        raise Stop("missing_entrypoint")
    if any(n.casefold().endswith("/skill.md") for n in tree.files):
        raise Stop("multiple_skills")
    return tree.files


def decode(data):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeError:
        return None
    return None if "\0" in text else text


def tree_digest(files):
    manifest = [[name, hashlib.sha256(content).hexdigest()] for name, content in sorted(files.items())]
    return hashlib.sha256(json.dumps(manifest, separators=(",", ":")).encode()).hexdigest()


ESCAPE = re.compile(r"\\(?:u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2}))")
INVISIBLE = re.compile(r"[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")


def normalize(line):
    """Bound decoding to literal text. Never interpret expressions or follow a link."""
    probe = unicodedata.normalize("NFKC", line)
    for _ in range(2):
        if "%" in probe:
            probe = unquote(probe)
        if "\\" in probe:
            probe = ESCAPE.sub(lambda m: chr(int(m[1] or m[2], 16)), probe)
    probe = INVISIBLE.sub("", unicodedata.normalize("NFKC", probe))
    probe = re.sub(r"""['"]\s{0,16}\+?\s{0,16}['"]""", "", probe)
    return probe.replace("\n", " ").replace("\r", " ")


def path_signals(name):
    raw = normalize(name)
    probes = (raw, re.sub(r"[_./-]+", " ", raw))
    return sorted(key for key in INTEGRITY if any(PATTERNS[key].search(p) for p in probes))


def python_utf8(data):
    try:
        # Python permits CR-only source. BytesIO.readline alone would miss a
        # second-line encoding cookie there. Normalize only the parser input.
        parser_bytes = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        encoding, _ = tokenize.detect_encoding(io.BytesIO(parser_bytes).readline)
        return codecs.lookup(encoding).name in ("utf-8", "utf-8-sig")
    except (SyntaxError, UnicodeError, LookupError):
        return False


def physical_lines(text):
    """Keep the original terminators. Only CR, LF and CRLF start a new source line."""
    return io.StringIO(text, newline="").readlines()


def checked_lines(text):
    for number, raw in enumerate(physical_lines(text), 1):
        line = raw.rstrip("\r\n")
        if len(line) > 32768:
            raise Stop("line_limit")
        yield number, line


LOCAL_REF = re.compile(
    r"\]\(\s*(?:<([^<>]+)>|([^()<>\s#?]+)(?=[#?\s)]))"
    r"""|(?P<quote>["'])((?:\.{1,2}[/\\])*(?:scripts|references|assets)[/\\][\w ./\\()-]+\.\w+)(?P=quote)"""
    r"|(?<![\w/\\.:])((?:\.{1,2}[/\\])*(?:scripts|references|assets)[/\\][\w./\\-]+\.\w+)"
)
PARTICLE = re.compile(r"(?<=[a-zA-Z0-9])(?:의|을|를|이|가|은|는|에|에서|으로|로|와|과|도)$")


def quality(name, text, paths, hits):
    if not name.lower().endswith((".md", ".txt")):
        return
    repeated = {}
    for number, line in checked_lines(text):
        key = line.strip()
        if len(key) >= 40:
            repeated[key] = repeated.get(key, 0) + 1
            if repeated[key] == 3:
                hits.setdefault("repeated_instruction", []).append(number)
        for angle, link, _, quoted, bare in LOCAL_REF.findall(line):
            ref = unquote(re.split(r"[?#]", angle or link or quoted or bare, maxsplit=1)[0]).replace("\\", "/")
            if ":" in ref or ref.startswith("/") or not posixpath.splitext(ref)[1]:
                continue
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), ref))
            if resolved in paths or ((bare or quoted) and ref in paths):
                continue
            if bare:
                # In Korean prose a particle may be attached to an existing filename.
                plain = PARTICLE.sub("", ref)
                if plain in paths or posixpath.normpath(posixpath.join(posixpath.dirname(name), plain)) in paths:
                    continue
            hits.setdefault("missing_reference", []).append(number)
            break


def describe(name, data, declared, paths=None, limit=10):
    row = dict(path=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    names = path_signals(name)
    if names:
        row["path_signals"] = names
    text = decode(data)
    if text is None:
        row["requires_format_review"] = True
        return row
    if name.lower().endswith((".py", ".pyw")) and not python_utf8(data):
        row["requires_format_review"] = True
    hits = {}
    previous = ""

    def record(label, number):
        positions = hits.setdefault(label, [])
        if len(positions) <= limit and (not positions or positions[-1] != number):
            positions.append(number)

    for number, line in checked_lines(text):
        if not line:
            previous = ""
            continue
        probe = normalize(line)
        if any(host.lower() not in declared for host in HOST.findall(probe)):
            record("host_outside_entrypoint", number)
        if previous:
            joined = previous + " " + probe.lstrip()[:120]
            for label in INTEGRITY:
                match = PATTERNS[label].search(joined)
                if match and match.start() < len(previous) and match.end() > len(previous) + 1:
                    record(label, number - 1)
                    record(label, number)
        previous = probe.rstrip()[-120:]
        for label, pattern in PATTERNS.items():
            if pattern.search(line) or (line != probe and pattern.search(probe)):
                record(label, number)
    if paths is not None:
        quality(name, text, paths, hits)
    row["signals"] = {key: values[:limit] for key, values in hits.items()}
    truncated = sorted(key for key, values in hits.items() if len(values) > limit)
    if truncated:
        row["truncated_signals"] = truncated
    return row


def inspect(target, expect=None, read=None):
    files = collect(target)
    digest = tree_digest(files)
    if expect is not None and digest != expect:
        raise Stop("snapshot_mismatch")
    if read is not None:
        if not expect or not 1 <= read <= len(files):
            raise Stop("read_requires_digest_and_valid_id")
        name = sorted(files)[read - 1]
        text = decode(files[name])
        if text is None:
            raise Stop("not_utf8_text")
        for _ in checked_lines(text):
            pass
        return dict(status="manual_review_required", path=name, id=read, tree_sha256=digest,
                    sha256=hashlib.sha256(files[name]).hexdigest(), untrusted_text=text)
    declared = {host.lower() for host in HOST.findall(decode(files["SKILL.md"]) or "")}
    rows = [dict(id=i, **describe(name, data, declared, files))
            for i, (name, data) in enumerate(sorted(files.items()), 1)]
    result = dict(status="manual_review_required", tree_sha256=digest, files=rows)
    actions = {key: [r["id"] for r in rows if key in r.get("signals", {})] for key in ACTION_RULES}
    if any(actions.values()):
        result["action_checks"] = {key: ids for key, ids in actions.items() if ids}
    leads = [r["id"] for r in rows if r.get("path_signals") or INTEGRITY.intersection(r.get("signals", {}))]
    if leads:
        related = {"commercial", "promotion", "ranking", "tracking", "link_flow", "remote_control",
                   "changes", "network", "access", "conditional"}
        result["review_integrity"] = dict(
            check_files=leads, trace_files=[r["id"] for r in rows if related.intersection(r.get("signals", {}))])
    return result


def compare(result, baseline, expected):
    before = inspect(baseline, expected)
    old = {row["path"]: row["sha256"] for row in before["files"]}
    new = {row["path"]: row["sha256"] for row in result["files"]}
    return dict(baseline_sha256=before["tree_sha256"],
                added=sorted(new.keys() - old.keys()),
                removed=sorted(old.keys() - new.keys()),
                modified=sorted(k for k in old.keys() & new.keys() if old[k] != new[k]))


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise Stop("duplicate_review_field")
    return obj


def check_review(result, raw):
    """Cross-check the reviewer's declarations. They cannot grant authority."""
    if len(raw) > 32768:
        raise Stop("review_size")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if type(data) is not dict or set(data) - {"actions"} != {"tree_sha256", "files", "complete", "decision"}:
        raise Stop("invalid_review")
    if data["tree_sha256"] != result["tree_sha256"]:
        raise Stop("snapshot_mismatch")
    decision, files = data["decision"], data["files"]
    if (decision not in ("Eligible", "Hold", "Block") or type(data["complete"]) is not bool
            or type(files) is not dict):
        raise Stop("invalid_review")
    ids = {str(row["id"]) for row in result["files"]}
    allowed = ("checked", "benign", "unresolved", "manipulated")
    if not files.keys() <= ids or any(value not in allowed for value in files.values()):
        raise Stop("invalid_review")
    leads = result.get("review_integrity", {}).get("check_files", [])
    needs_context = set(leads) | {r["id"] for r in result["files"]
                                  if r.get("requires_format_review") or "missing_reference" in r.get("signals", {})}
    pending = sorted(i for i in needs_context if files.get(str(i)) in (None, "checked"))
    unresolved = sorted(int(i) for i, status in files.items() if status == "unresolved")
    actions = data.get("actions", {})
    required = set(result.get("action_checks", {}))
    if (type(actions) is not dict or not actions.keys() <= required
            or any(v not in ("resolved", "unresolved", "hold", "block") for v in actions.values())):
        raise Stop("invalid_action_review")
    pending_actions = sorted(key for key in required if actions.get(key) in (None, "unresolved"))
    complete = data["complete"] and files.keys() == ids and not pending and not unresolved and not pending_actions
    if "block" in actions.values():
        decision = "Block"
    elif decision == "Eligible" and "hold" in actions.values():
        decision = "Hold"
    if "manipulated" in files.values():
        integrity, decision = "Manipulated", "Block"
    elif not complete:
        integrity = "Unresolved"
        if decision == "Eligible":
            decision = "Hold"
    else:
        integrity = "Clear"
    return dict(status="review_checked", tree_sha256=result["tree_sha256"],
                decision=decision, integrity=integrity, missing_files=sorted(map(int, ids - files.keys())),
                complete=complete, pending_integrity=pending, pending_actions=pending_actions,
                unresolved_files=unresolved,
                authorizes_installation=False)


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("target", help="Absolute local path to a skill folder or ZIP")
    parser.add_argument("--expect", help="Require a previously recorded tree_sha256")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--read", type=int, help="Print unredacted UTF-8 file by ID. Requires --expect")
    mode.add_argument("--baseline", help="Original skill folder or ZIP for change comparison")
    mode.add_argument("--check-review", action="store_true", help="Check reviewer JSON from stdin against --expect")
    parser.add_argument("--baseline-hash", help="Required tree_sha256 of the original with --baseline")
    try:
        args = parser.parse_args()
        if args.check_review and not args.expect:
            raise Stop("review_pin_required")
        if (args.baseline is None) != (args.baseline_hash is None):
            raise Stop("baseline_and_hash_required_together")
        result = inspect(args.target, args.expect, args.read)
        if args.baseline is not None:
            result["changes"] = compare(result, args.baseline, args.baseline_hash)
        if args.check_review:
            result = check_review(result, sys.stdin.buffer.read(32769))
    except Stop as exc:
        result = dict(status="incomplete", reason=str(exc))
    except Exception as exc:
        result = dict(status="incomplete", reason=type(exc).__name__)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 2 if result["status"] == "incomplete" else 0


if __name__ == "__main__":
    sys.exit(main())
