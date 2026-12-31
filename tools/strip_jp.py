"""Export only the reviewed English fields for the title metadata."""
from argparse import ArgumentParser
import json
from kbo import DEST, TRANSLATION, WORK, require, extract, rebuild

def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    working = WORK / "translation/en/title.json"
    rows = json.loads(working.read_text(encoding="utf-8"))
    fields = [{k: row[k] for k in ("id", "source_sha256", "en")} for row in rows]
    original = (DEST / "original.sfo").read_bytes()
    rebuild(original, fields)
    by_id = {r["id"]: r for r in extract(original)}
    for row, full in zip(fields, rows):
        require(row["en"].isascii(), "Check non-ASCII title manually before export")
        require(full["jp"] == by_id[row["id"]]["jp"], "Source differs from original")
        print(row["id"], ascii(row["en"]))
    print("Export", working.name, "->", TRANSLATION.name)
    if args.write:
        TRANSLATION.write_text(json.dumps(fields, indent=2) + "\n", encoding="utf-8", newline="\n")
    else:
        print("Dry run. No files written.")

if __name__ == "__main__":
    main()
