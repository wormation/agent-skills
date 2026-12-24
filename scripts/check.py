"""Check skill links, size limits, shared copies and evaluations. Standard library only."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent).resolve()
MAX_LINES = 200
errors = []


def prose(path):
    """Return the text without fenced code blocks."""
    return re.sub(r"^```.*?^```", "", path.read_text(), flags=re.M | re.S)


def anchors(path):
    """Return heading anchors the way GitHub generates them."""
    titles = re.findall(r"^#{1,6} (.+)$", prose(path), flags=re.M)
    return {re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-") for t in titles}


def links(path, inside):
    """Check relative links in path and return the files they point to."""
    found = set()
    for target in re.findall(r"\]\(([^)\s]+)\)", prose(path)):
        if re.match(r"[a-z]+:", target):
            continue
        name, _, anchor = target.partition("#")
        file = (path.parent / name).resolve() if name else path
        where = f"{path.relative_to(ROOT)}: {target}"
        if not file.is_relative_to(inside):
            errors.append(f"{where} leaves {inside.name}")
        elif not file.exists():
            errors.append(f"{where} does not exist")
        elif anchor and anchor not in anchors(file):
            errors.append(f"{where} has no such heading")
        else:
            found.add(file)
    return found


skills = sorted(p.parent for p in ROOT.glob("skills/*/SKILL.md"))
if not skills:
    errors.append("no skills found")
for skill in skills:
    main = skill / "SKILL.md"
    references = set(skill.glob("references/**/*.md"))
    linked = links(main, skill)
    for missing in sorted(references - linked):
        errors.append(f"{missing.relative_to(ROOT)} is not linked from SKILL.md")
    for reference in sorted(references):
        if links(reference, skill) - {reference}:
            errors.append(f"{reference.relative_to(ROOT)} links to another skill file")
    for path in [main, *sorted(references)]:
        count = len(path.read_text().splitlines())
        if count > MAX_LINES:
            errors.append(f"{path.relative_to(ROOT)} has {count} lines, limit {MAX_LINES}")

# Starters replace these strings, so each must still occur.
starters = ROOT / "skills/wormation-plugin-development/assets/starters"
if starters.is_dir():
    text = "".join(f.read_text() for f in starters.rglob("*") if f.is_file())
    for name in ("api.acme.example", "acme-records", "acme.records", "Acme Records"):
        if name not in text:
            errors.append(f"starters no longer contain {name}, which `plugin_lab.py new` replaces")

# Skills install separately, so both need this table. Edit one and copy it.
copies = sorted(ROOT.glob("skills/*/references/requirements.md"))
if len(copies) != 2 or copies[0].read_bytes() != copies[1].read_bytes():
    errors.append("requirements.md must be identical in the development and packaging skills")

links(ROOT / "README.md", ROOT)

ids = [case["id"] for case in json.loads((ROOT / "evals/evals.json").read_text())["evals"]]
if len(ids) != len(set(ids)):
    errors.append("evals.json contains duplicate IDs")

print("\n".join(errors) or f"{len(skills)} skills passed.")
sys.exit(bool(errors))
