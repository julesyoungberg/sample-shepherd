"""The Claude skill in skills/sample-shepherd/ teaches agents commands; they must still parse."""
from __future__ import annotations

import re
import shlex
from pathlib import Path

from sample_shepherd.cli import build_parser

SKILL = Path(__file__).resolve().parents[1] / "skills" / "sample-shepherd" / "SKILL.md"


def test_skill_has_frontmatter():
    text = SKILL.read_text()
    assert re.match(r"---\nname: sample-shepherd\ndescription: .+\n---\n", text)


def test_skill_commands_parse():
    lines = [
        line.split("#")[0].strip()
        for block in re.findall(r"```bash\n(.*?)```", SKILL.read_text(), re.S)
        for line in block.splitlines()
    ]
    commands = [line for line in lines if line.startswith("sample-shepherd ")]
    assert len(commands) > 10
    for command in commands:
        build_parser().parse_args(shlex.split(command)[1:])   # exits on an unknown command or flag
