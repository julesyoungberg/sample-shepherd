"""Build the CLI as a PyInstaller onedir sidecar for the desktop app.

Run from the repo root with the build extra installed:
    uv pip install -e '.[build]' && .venv/bin/python app/sidecar/build.py

Output: app/src-tauri/sidecar/sample-shepherd/, which the app spawns in place of
`sample-shepherd` on PATH. Onedir, not onefile, so a launch doesn't unpack anything first.
"""

import os
import shutil
import tomllib
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "app" / "src-tauri" / "sidecar"


def data_args(work: Path) -> list[str]:
    """--add-data for each file the wheel force-includes, at the same package path, so the
    code finds it next to its modules as in an installed wheel."""
    with open(ROOT / "pyproject.toml", "rb") as f:
        include = tomllib.load(f)["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"]
    args = []
    for src, dest in include.items():
        src_path = ROOT / src
        if src_path.is_file():
            # --add-data can't rename a file, so stage it under its wheel name.
            staged = work / Path(dest).name
            shutil.copyfile(src_path, staged)
            src_path, dest = staged, str(Path(dest).parent)
        args += ["--add-data", f"{src_path}{os.pathsep}{dest}"]
    return args


def main() -> None:
    work = ROOT / "build" / "sidecar"
    work.mkdir(parents=True, exist_ok=True)
    args = [
        str(Path(__file__).with_name("entry.py")),
        "--name", "sample-shepherd",
        "--onedir",
        "--noconfirm",
        "--console",
        "--paths", str(ROOT / "src"),
        "--collect-submodules", "sample_shepherd",
        "--collect-data", "sample_shepherd",  # events.schema.json
        "--distpath", str(OUT),
        "--workpath", str(work),
        "--specpath", str(work),
    ]
    PyInstaller.__main__.run(args + data_args(work))


if __name__ == "__main__":
    main()
