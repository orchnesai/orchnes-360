#!/usr/bin/env python3
"""Validate the repository's conservative Agent Skills frontmatter subset."""
import json
import os
import re
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_LINES = 500  # keep SKILL.md lean; move detail to references/
MAX_SOURCE_BYTES = 2 * 1024 * 1024
ALLOWED_FIELDS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
FIELD_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*):(?:[ \t]+(.*))?$")
METADATA_RE = re.compile(r"^( +)([A-Za-z0-9_.-]+):[ \t]+(.+)$")


def repository_path(root: Path, relative: Path | str, *, directory=False, either=False) -> Path:
    """Require an in-tree regular file/directory; reject symlink components."""
    rel = Path(relative)
    if rel.is_absolute() or not rel.parts or ".." in rel.parts:
        raise ValueError("unsafe repository path")
    current = root
    if current.is_symlink() or not current.is_dir():
        raise ValueError("invalid repository root")
    for i, part in enumerate(rel.parts):
        current = current / part
        mode = current.lstat().st_mode
        if stat.S_ISLNK(mode):
            raise ValueError("symbolic links are not allowed in skill sources")
        if i != len(rel.parts) - 1:
            if not stat.S_ISDIR(mode):
                raise ValueError("invalid repository directory")
        elif not ((either and (stat.S_ISREG(mode) or stat.S_ISDIR(mode))) or
                  (directory and stat.S_ISDIR(mode)) or
                  (not directory and stat.S_ISREG(mode))):
            raise ValueError("expected regular repository file or directory")
    return current


def bounded_regular_bytes(file: Path, maximum: int) -> bytes:
    if file.is_symlink() or not file.is_file():
        raise ValueError("expected regular source or input file")
    # Where supported, also refuse a final symlink or FIFO introduced before open.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(file, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
            raise ValueError("expected bounded regular source file")
        data = stream.read(maximum + 1)
    if len(data) > maximum:
        raise ValueError("source file is too large")
    return data


def source_bytes(root: Path, relative: Path | str) -> bytes:
    return bounded_regular_bytes(repository_path(root, relative), MAX_SOURCE_BYTES)


def skill_paths(root: Path) -> list[Path]:
    folder = repository_path(root, "skills", directory=True)
    paths = sorted(folder.iterdir())
    if not paths:
        raise ValueError("no skill directories")
    for path in paths:
        repository_path(root, path.relative_to(root), directory=True)
    return paths


def check_tree(root: Path, folder: Path):
    """Check unreferenced files as well, because installers copy whole skills."""
    def fail_walk(error):
        raise error

    for base, dirs, files in os.walk(folder, followlinks=False, onerror=fail_walk):
        for name in dirs + files:
            path = Path(base) / name
            repository_path(root, path.relative_to(root), either=True)


def scalar(raw: str) -> str:
    """Single-line strings only: plain, JSON-compatible double, YAML single quoted."""
    raw = raw.strip()
    if not raw:
        raise ValueError("empty scalar")
    if raw.startswith('"'):
        try:
            value, end = json.JSONDecoder().raw_decode(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("invalid quoted scalar") from exc
        rest = raw[end:]
    elif raw.startswith("'"):
        match = re.match(r"^'((?:[^']|'')*)'", raw)
        if not match:
            raise ValueError("invalid quoted scalar")
        value = match[1].replace("''", "'")
        rest = raw[match.end():]
    else:
        value = re.split(r"[ \t]+#", raw, maxsplit=1)[0].rstrip()
        rest = ""
        if (not value or value[0] in "-?:,[]{}#&*!|>%@`" or
                re.search(r":(?:\s|$)", value) or
                re.fullmatch(r"(?i:true|false|yes|no|on|off|null|~|[+-]?\d[\d_.eE+-]*|[+-]?\.inf|\.nan)", value) or
                re.fullmatch(r"(?i:[+-]?0[xob][0-9a-f_]+|[+-]?\.\d[\d_eE+-]*|[+-]?\d+(?::\d{1,2})+(?:\.\d+)?)", value) or
                re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}(?:[Tt ]\d.*)?", value)):
            raise ValueError("unsupported plain scalar; quote it")
    if rest.strip() and not re.fullmatch(r"[ \t]+#.*", rest):
        raise ValueError("unexpected text after quoted scalar")
    if (not isinstance(value, str) or not value.strip() or
            any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or 0xd800 <= ord(c) <= 0xdfff
                for c in value)):
        raise ValueError("expected nonempty single-line string")
    return value


def parse_frontmatter(text: str) -> dict:
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("missing YAML frontmatter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("unterminated frontmatter; use an exact --- delimiter") from exc
    fields = {}
    active_metadata = False
    metadata_block = False
    metadata_indent = None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith(" "):
            entry = METADATA_RE.fullmatch(line)
            if not active_metadata or not entry or len(entry[1]) < 2:
                raise ValueError("unsupported nested frontmatter")
            if metadata_indent is None:
                metadata_indent = len(entry[1])
            if len(entry[1]) != metadata_indent or entry[2] in fields["metadata"]:
                raise ValueError("duplicate or improperly indented metadata")
            fields["metadata"][entry[2]] = scalar(entry[3])
            continue
        entry = FIELD_RE.fullmatch(line)
        if not entry:
            raise ValueError("malformed frontmatter line")
        key, value = entry[1], entry[2] or ""
        if key in fields:
            raise ValueError("duplicate frontmatter key")
        active_metadata = key == "metadata" and (not value.strip() or value.lstrip().startswith("#"))
        if active_metadata:
            metadata_block = True
            fields[key] = {}
            metadata_indent = None
        elif key == "metadata":
            if value.strip() != "{}":
                raise ValueError("metadata must be a simple mapping")
            fields[key] = {}
        else:
            fields[key] = scalar(value)
    if metadata_block and not fields["metadata"]:
        raise ValueError("metadata must be a mapping, not null")
    return fields


def check(skill_dir: Path, *, root: Path | None = None) -> list[str]:
    root = (ROOT if root is None else root).absolute()
    skill_dir = skill_dir.absolute()
    skill = skill_dir.name
    errors = []
    try:
        relative = skill_dir.relative_to(root)
        repository_path(root, relative, directory=True)
        check_tree(root, skill_dir)
        text = source_bytes(root, relative / "SKILL.md").decode("utf-8")
        fm = parse_frontmatter(text)
    except (OSError, ValueError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        return [f"{skill}: invalid skill source ({message})"]
    name, desc = fm.get("name", ""), fm.get("description", "")
    extra = sorted(set(fm) - ALLOWED_FIELDS)
    if extra:
        errors.append(f"{skill}: frontmatter fields not in spec: {', '.join(extra)}")
    if not isinstance(name, str) or not NAME_RE.fullmatch(name) or len(name) > 64:
        errors.append(f"{skill}: invalid name")
    if name != skill:
        errors.append(f"{skill}: name must equal folder name")
    if not isinstance(desc, str) or not desc.strip() or len(desc) > 1024:
        errors.append(f"{skill}: description empty or > 1024 chars")
    if len(text.splitlines()) > MAX_LINES:
        errors.append(f"{skill}: SKILL.md over {MAX_LINES} lines")
    try:
        source_bytes(root, Path("evals") / f"{skill}.md")
    except (OSError, ValueError):
        errors.append(f"{skill}: missing or unsafe eval source")
    try:
        readme = source_bytes(root, "README.md").decode("utf-8")
        if f"skills/{skill}/SKILL.md" not in readme:
            errors.append(f"{skill}: not listed in README.md")
    except (OSError, ValueError):
        errors.append(f"{skill}: missing or unsafe README source")
    for ref in re.findall(r"`(references/[^`]+)`", text):
        try:
            clean = ref.rstrip("/")
            parts = clean.split("/")
            if (any(part in ("", ".", "..") for part in parts) or
                    re.search(r"[\\:\x00-\x1f]", clean)):
                raise ValueError("unsafe reference")
            repository_path(root, relative.joinpath(*parts), either=True)
        except (OSError, ValueError):
            errors.append(f"{skill}: missing or unsafe reference: {ref!r}")
    return errors


def main() -> int:
    try:
        skills = skill_paths(ROOT)
    except (OSError, ValueError):
        print("ERROR missing, empty or unsafe skill catalog")
        return 1
    errors = [e for s in skills for e in check(s)]
    for e in errors:
        print(f"ERROR {e}")
    print(f"{len(skills)} skills checked, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
