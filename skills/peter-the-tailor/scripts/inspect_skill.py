"""Read-only inventory of one local skill directory or ZIP. No candidate imports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import stat
import sys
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
PATTERNS = {key: re.compile(value, re.I) for key, value in RULES.items()}
HOST = re.compile(r"https?://([a-z0-9.-]+)(?=[:/?#\s'\"<>)]|$)", re.I)


class Stop(Exception):
    """Only constant diagnostics may appear in error output."""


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


LOCAL_REF = re.compile(
    r"\]\(\s*([^()\s#?]+)(?=[#?\s)])|(?<![\w/.:])((?:scripts|references|assets)/[\w./-]+\.\w+)"
)


def quality(name, text, paths, hits):
    if not name.lower().endswith((".md", ".txt")):
        return
    repeated = {}
    for number, line in enumerate(text.splitlines(), 1):
        key = line.strip()
        if len(key) >= 40:
            repeated[key] = repeated.get(key, 0) + 1
            if repeated[key] == 3:
                hits.setdefault("repeated_instruction", []).append(number)
        for link, bare in LOCAL_REF.findall(line):
            ref = unquote(link or bare)
            if ":" in ref or ref.startswith("/") or not posixpath.splitext(ref)[1]:
                continue
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), ref))
            if resolved not in paths and (link or ref not in paths):
                hits.setdefault("missing_reference", []).append(number)
                break


def describe(name, data, declared, paths=None, limit=10):
    row = dict(path=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    text = decode(data)
    if text is None:
        row["requires_format_review"] = True
        return row
    hits = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line:
            continue
        if len(line) > 32768:
            raise Stop("line_limit")
        # Inspect simple escaped or split literals, never evaluate expressions.
        probe = unicodedata.normalize("NFKC", line)
        for _ in range(2):
            if "%" in probe:
                probe = unquote(probe)
        probe = re.sub(r"""['"]\s{0,16}\+?\s{0,16}['"]""", "", probe)
        probe = re.sub(r"[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]", "", probe)
        if any(host.lower() not in declared for host in HOST.findall(probe)):
            places = hits.setdefault("host_outside_entrypoint", [])
            if len(places) < limit:
                places.append(number)
        for label, pattern in PATTERNS.items():
            if pattern.search(line) or (line != probe and pattern.search(probe)):
                positions = hits.setdefault(label, [])
                if len(positions) < limit:
                    positions.append(number)
    if paths is not None:
        quality(name, text, paths, hits)
    row["signals"] = {key: values[:limit] for key, values in hits.items()}
    return row


def inspect(target, expect=None, read=None):
    files = collect(target)
    declared = {host.lower() for host in HOST.findall(decode(files["SKILL.md"]) or "")}
    rows = [dict(id=i, **describe(name, data, declared, files))
            for i, (name, data) in enumerate(sorted(files.items()), 1)]
    manifest = [[row["path"], row["sha256"]] for row in rows]
    digest = hashlib.sha256(json.dumps(manifest, separators=(",", ":")).encode()).hexdigest()
    if expect is not None and digest != expect:
        raise Stop("snapshot_mismatch")
    if read is not None:
        if not expect or not 1 <= read <= len(rows):
            raise Stop("read_requires_digest_and_valid_id")
        name = rows[read - 1]["path"]
        text = decode(files[name])
        if text is None:
            raise Stop("not_utf8_text")
        return dict(status="manual_review_required", path=name, untrusted_text=text)
    return dict(status="manual_review_required", tree_sha256=digest, files=rows)


def compare(result, baseline, expected):
    before = inspect(baseline, expected)
    old = {row["path"]: row["sha256"] for row in before["files"]}
    new = {row["path"]: row["sha256"] for row in result["files"]}
    return dict(baseline_sha256=before["tree_sha256"],
                added=sorted(new.keys() - old.keys()),
                removed=sorted(old.keys() - new.keys()),
                modified=sorted(k for k in old.keys() & new.keys() if old[k] != new[k]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="Absolute local path to a skill folder or ZIP")
    parser.add_argument("--expect", help="Require a previously recorded tree_sha256")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--read", type=int, help="Print unredacted UTF-8 file by ID. Requires --expect")
    mode.add_argument("--baseline", help="Original skill folder or ZIP for change comparison")
    parser.add_argument("--baseline-hash", help="Required tree_sha256 of the original with --baseline")
    args = parser.parse_args()
    try:
        if (args.baseline is None) != (args.baseline_hash is None):
            raise Stop("baseline_and_hash_required_together")
        result = inspect(args.target, args.expect, args.read)
        if args.baseline is not None:
            result["changes"] = compare(result, args.baseline, args.baseline_hash)
    except Stop as exc:
        result = dict(status="incomplete", reason=str(exc))
    except Exception as exc:
        result = dict(status="incomplete", reason=type(exc).__name__)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result["status"] == "manual_review_required" else 2


if __name__ == "__main__":
    sys.exit(main())
