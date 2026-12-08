#!/usr/bin/env python3
"""A fake ep-series-sysex tools/sound_tool.py for tests: a folder stands in for the riddim.

$FAKE_EP_ROOT/slots/NNN    slot NNN's sound: the uploaded raw PCM; NNN.name holds its name
$FAKE_EP_ROOT/calls.log    one line per call

Only what sample-shepherd uses: `--product P list --json` and `--product P put SLOT --in PCM
--name NAME --channels 1 --samplerate R`. Like the real tool, put refuses a filled slot.
"""
import json, os, sys
from pathlib import Path

ROOT = Path(os.environ["FAKE_EP_ROOT"])
SLOTS = ROOT / "slots"
SLOTS.mkdir(parents=True, exist_ok=True)
with (ROOT / "calls.log").open("a") as log:
    log.write(" ".join(sys.argv[1:]) + "\n")

args = sys.argv[1:]
if args[:2] != ["--product", "ep40"]:
    sys.exit("fake sound_tool: expected --product ep40 first")
cmd, rest = args[2], args[3:]
if cmd == "list" and rest == ["--json"]:
    nodes = [{"id": int(p.name), "size": p.stat().st_size, "flags": 0,
              "name": (SLOTS / f"{p.name}.name").read_text()}
             for p in sorted(SLOTS.iterdir()) if p.name.isdigit()]
    print(json.dumps(nodes))
elif cmd == "put":
    slot = int(rest[0])
    opts = dict(zip(rest[1::2], rest[2::2]))
    dest = SLOTS / f"{slot:03d}"
    if dest.exists():
        sys.exit(f"slot {slot} is occupied; to replace it pass --acknowledge-overwrite")
    dest.write_bytes(Path(opts["--in"]).read_bytes())
    (SLOTS / f"{slot:03d}.name").write_text(opts["--name"])
    print(f"uploaded slot {slot}")
else:
    sys.exit(f"fake sound_tool: unsupported {args}")
