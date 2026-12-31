"""README links to repo files by full GitHub URL so they work on PyPI too; those files must exist."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/julesyoungberg/sample-shepherd/"


def test_readme_repo_links_point_to_existing_files():
    readme = (ROOT / "README.md").read_text()
    relative = re.findall(r"\]\((?!https?://|#)([^)]+)\)", readme)
    assert not relative, f"relative links break on PyPI: {relative}"
    paths = re.findall(re.escape(REPO) + r"(?:blob|tree|raw)/main/([^)#\s]+)", readme)
    assert paths
    missing = [p for p in paths if not (ROOT / p).exists()]
    assert not missing, f"README links to files that don't exist: {missing}"
