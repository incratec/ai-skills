#!/usr/bin/env python3
"""Build upload ZIPs for every skill: one with the skill folder (Claude), one flat (Copilot, ChatGPT, Gemini)."""
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Needs a Claude Code transcript and Claude tools, so it gets no ZIP for the other platforms.
CLAUDE_ONLY = {"chat-review"}
STAMP = (2026, 1, 1, 0, 0, 0)


def check(skill):
    """Return the problems that would make an upload fail."""
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    head = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not head:
        return ["no frontmatter"]
    name = re.search(r"^name:\s*\"?([^\"\n]+?)\"?\s*$", head[1], re.M)
    desc = re.search(r"^description:\s*(.+)$", head[1], re.M)
    problems = []
    if not name or name[1] != skill.name:
        problems.append("name differs from the folder name")
    elif len(name[1]) > 64 or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name[1]):
        problems.append("name is not a valid slug")
    if not desc or not 1 <= len(desc[1].strip().strip('"')) <= 1024:
        problems.append("description missing or longer than 1024 characters")
    if not any((d / "LICENSE").is_file() for d in (skill, skill.parents[1])):
        problems.append("no LICENSE in the skill or its plugin")
    if any(p.is_symlink() for p in [*skill.rglob("*"), skill.parents[1] / "LICENSE"]):
        problems.append("contains a symbolic link")
    return problems


def snapshot(target):
    """Export the git index. Only committed or staged content can reach an archive."""
    subprocess.run(["git", "checkout-index", "--all", f"--prefix={target}/"], cwd=ROOT, check=True)
    return Path(target)


def files(skill):
    return [p for p in sorted(skill.rglob("*")) if p.is_file() and not p.name.startswith((".", "test_"))]


def write(target, skill, prefix):
    """Write the skill files plus the plugin's LICENSE, which must accompany every copy."""
    entries = [(p, p.relative_to(skill).as_posix()) for p in files(skill)]
    if not (skill / "LICENSE").exists():
        entries.append((skill.parents[1] / "LICENSE", "LICENSE"))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for p, name in entries:
            info = zipfile.ZipInfo(prefix + name, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())


def main(out=ROOT / "dist"):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as source:
        return build(snapshot(source), out)


def build(source, out):
    skills = sorted(p.parent for p in source.glob("*/skills/*/SKILL.md"))
    bad = {s.name: check(s) for s in skills if check(s)}
    if bad or not skills:
        for name, problems in bad.items():
            print(f"{name}: {', '.join(problems)}", file=sys.stderr)
        return 1
    # Build everything first. A failed run leaves the last good archives untouched.
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tmp = Path(tmp)
        for s in skills:
            write(tmp / f"{s.name}-claude.zip", s, s.name + "/")
            if s.name not in CLAUDE_ONLY:
                write(tmp / f"{s.name}-copilot-chatgpt-gemini.zip", s, "")
            print(s.name)
        new = {p.name for p in tmp.iterdir()}
        for name in new:
            (tmp / name).replace(out / name)
    # Only the default folder belongs to this script: remove ZIPs of renamed or deleted skills there.
    if out.resolve() == ROOT / "dist":
        for pattern in ("*-claude.zip", "*-copilot-chatgpt-gemini.zip"):
            for old in out.glob(pattern):
                if old.name not in new:
                    old.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
