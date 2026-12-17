"""Run the README Quick Start and check every `print(...)  # expected` comment.

Keeps the PyPI page in sync with the bundled dataset.
"""
import re
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
PRINT_RE = re.compile(r"^print\((?P<expr>.+)\)\s+#\s*(?P<expected>.+?)\s*$")


def _quick_start_block() -> str:
    text = README.read_text(encoding="utf-8")
    section = text.split("## Quick Start", 1)[1]
    return section.split("```python", 1)[1].split("```", 1)[0]


def test_readme_quick_start_outputs_match():
    ns: dict = {}
    checked = 0
    for line in _quick_start_block().splitlines():
        m = PRINT_RE.match(line.strip())
        if not m:
            exec(line.strip(), ns) if line.strip() and not line.strip().startswith("#") else None
            continue
        expected = re.sub(r"\s+\(.*\)$", "", m["expected"])  # drop "(explanation)"
        actual = str(eval(m["expr"], ns))
        assert actual == expected, f"README: {m['expr']} -> {actual!r}, documented {expected!r}"
        checked += 1
    assert checked >= 10


def test_readme_tag_table_and_regions_match_stats():
    from travelpurpose import TravelPurpose

    stats = TravelPurpose().stats()
    text = README.read_text(encoding="utf-8")
    for tag, count in stats["tags"].items():
        assert re.search(rf"\| `{tag}` \|[^|]*\| {count} \|", text), f"tag table: {tag} should be {count}"
    for region, count in stats["regions"].items():
        assert re.search(rf"\*\*{re.escape(region)}\*\*: {count} cit", text), f"regions: {region} should be {count}"
