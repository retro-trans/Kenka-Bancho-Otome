"""English captions for completed display pages. No game files or memory are modified."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import sys

from kbo import WORK, TITLE, require, sha
from pages import masks

DATA = WORK / "translation/en"
dialogue = json.loads((DATA / "apr04.en.json").read_text(encoding="utf-8"))
run = WORK / "ui" / dialogue["capture"]
rows = dialogue["rows"]


def fingerprint(image):
    import numpy as np
    glyph, mask = masks(image)
    return sha(np.packbits(mask).tobytes()) if glyph >= 190 else None


def lookup(image):
    value = fingerprint(image)
    return [r for r in rows if value == r["fingerprint"]]


def verify():
    for i, r in enumerate(rows, 1):
        require(r["id"] == f"apr04.{i:03}" and r["en"].strip(), "Bad record")
        source = run / r["frame"]
        if r.get("area"):
            require(sha(source.read_bytes()) == r["fingerprint"], "History changed")
        else:
            require(r in lookup(source), f"Source changed at {r['id']}")
    for file, expected in (("0021", []), ("0036", []), ("0048", ["apr04.089"])):
        require([r["id"] for r in lookup(run / (file + ".png"))] == expected, file)
    print(f"{len(rows)} records verified, including one history entry.")
    print("Held-out partial text, menu and restored save passed.")


def live(session):
    sys.path.insert(0, str(WORK / "emulator/vita3k"))
    from vita3k_headless import Vita3K
    records = (session / "session.jsonl").read_text(encoding="utf-8").splitlines()
    ready = next(x for x in map(json.loads, records) if x.get("ready"))
    game = Vita3K(ready["port"])
    state = game.status()
    require(state["title_id"] == TITLE and state["pid"] == ready["status"]["pid"],
            "This session has ended or changed")
    return BytesIO(game.screenshot())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arg = cli.add_mutually_exclusive_group(required=True)
    arg.add_argument("--check", action="store_true")
    arg.add_argument("--live", type=Path)
    arg.add_argument("--image", type=Path)
    arg.add_argument("--find")
    opts = cli.parse_args()
    if opts.check:
        return verify()
    if opts.find:
        matches = [r for r in rows if opts.find.lower() in (r['id'] + " " + r['en']).lower()]
    else:
        matches = lookup(live(opts.live) if opts.live else opts.image)
    for r in matches:
        print(r["id"], r["speaker"] or "Narration", ascii(r["en"]), r["frame"])
    if not matches:
        print("No matching completed page.")


if __name__ == "__main__":
    main()
