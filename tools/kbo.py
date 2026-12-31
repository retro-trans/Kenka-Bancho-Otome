"""PCSG00829 source verification and isolated title metadata test. Python 3.11+."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
PKG = WORK / "output/Kenka Bancho Otome (Japan).pkg"
TRANSLATION = WORK / "translation/en/title.en.json"
DEST = WORK / "source/metadata"
TITLE = "PCSG00829"
CONTENT = "JP0365-PCSG00829_00-0000000000000000"
EXPECTED = "6dc26532058bd9e63e5b124641f5091e4f66bb43283d87f0595c1441a4086079"
FIELDS = ("STITLE", "TITLE")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source(path):
    with path.open("rb") as f:
        header = f.read(0x1150)
        require(header[:4] == b"\x7fPKG" and len(header) == 0x1150, "Bad PKG header")
        require(int.from_bytes(header[24:32], "big") == path.stat().st_size == 1601685536,
                "Unexpected package length")
        require(header[48:84] == CONTENT.encode(), "Unexpected content ID")
        f.seek(0)
        require(hashlib.file_digest(f, "sha256").hexdigest() == EXPECTED, "Wrong package SHA-256")
    # This exact revision has a type 14 metadata entry containing PARAM.SFO.
    tag, length, pos, size = struct.unpack_from(">4I", header, 0x310)
    require((tag, length, pos, size) == (14, 56, 0xc10, 0x530), "Unexpected SFO location")
    data = header[pos:pos + size]
    require(hashlib.sha256(data).digest() == header[0x330:0x350], "Bad SFO checksum")
    return data


def parse(data):
    require(len(data) >= 20, "Truncated SFO")
    magic, version, keys, values, count = struct.unpack_from("<4s4I", data)
    require(magic == b"\0PSF" and version == 0x101, "Bad SFO header")
    require(20 + count * 16 <= keys <= values <= len(data), "Invalid tables")
    entries = {}
    ranges = []
    for index in range(count):
        entry = 20 + 16 * index
        key, fmt, size, cap, off = struct.unpack_from("<HHIII", data, entry)
        end = data.find(b"\0", keys + key, values)
        require(end > keys + key, "Invalid key offset")
        name = data[keys + key:end].decode("ascii")
        start = values + off
        require(name not in entries and 0 < size <= cap and start + cap <= len(data),
                f"Bad entry {name}")
        require(all(start >= b or start + cap <= a for a, b in ranges), f"Overlap at {name}")
        ranges.append((start, start + cap))
        value = data[start:start + size]
        if fmt == 0x204:
            require(value.endswith(b"\0") and b"\0" not in value[:-1], f"Bad string {name}")
            value = value[:-1].decode("utf-8")
        entries[name] = (value, entry + 4, start, cap)
    return entries


def extract(data):
    fields = parse(data)
    for key, expected in (("TITLE_ID", TITLE), ("CONTENT_ID", CONTENT),
                          ("APP_VER", "01.00"), ("VERSION", "01.01")):
        require(fields[key][0] == expected, f"Unexpected {key}")
    rows = []
    for name in FIELDS:
        value, _, start, cap = fields[name]
        require(isinstance(value, str), f"Wrong format for {name}")
        rows.append(dict(id=f"{TITLE}.sfo.{name}", jp=value,
                         source_sha256=sha(value.encode()), offset=start,
                         capacity_including_nul=cap))
    return rows


def rebuild(data, translations):
    fields = parse(data)
    rows = extract(data)
    by_id = {r["id"]: r for r in translations}
    require(len(translations) == len(by_id) and set(by_id) == {r["id"] for r in rows},
            "Missing, duplicate or unknown record")
    result = bytearray(data)
    for name, row in zip(FIELDS, rows):
        target = by_id[row["id"]]
        require(target["source_sha256"] == row["source_sha256"], f"Stale {name}")
        en = target["en"]
        require(isinstance(en, str) and en.strip() and en.isprintable(), f"Bad text for {name}")
        raw = en.encode() + b"\0"
        _, length, start, cap = fields[name]
        require(len(raw) <= cap, f"{name} exceeds {cap} bytes")
        struct.pack_into("<I", result, length, len(raw))
        result[start:start + cap] = raw.ljust(cap, b"\0")
    result = bytes(result)
    check = parse(result)
    require(len(result) == len(data) and check.keys() == fields.keys(), "Table changed")
    for key, entry in fields.items():
        expected = by_id[f"{TITLE}.sfo.{key}"]["en"] if key in FIELDS else entry[0]
        require(check[key] == (expected, *entry[1:]), f"Readback failed at {key}")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="Save local metadata fixtures only")
    cli.add_argument("--pkg", type=Path, default=PKG)
    args = cli.parse_args()
    data = source(args.pkg)
    rows = extract(data)
    require(rebuild(data, [dict(row, en=row["jp"]) for row in rows]) == data,
            "Original metadata round trip failed")
    targets = json.loads(TRANSLATION.read_text(encoding="utf-8"))
    result = rebuild(data, targets)
    working = TRANSLATION.with_name("title.json")
    english = {r["id"]: r["en"] for r in targets}
    bilingual = [dict(r, en=english[r["id"]]) for r in rows]
    print("Verified", EXPECTED, "SFO", sha(data), "round trip OK")
    for row in extract(result):
        print(row["id"], hex(row["offset"]), ascii(row["jp"]),
              len(row["jp"].encode()) + 1, "/", row["capacity_including_nul"], "bytes")
    print("Standalone SFO test", sha(result), "->", DEST)
    if not working.exists():
        print("Initialize local working file", working)
    if args.write:
        DEST.mkdir(parents=True, exist_ok=True)
        (DEST / "title.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")
        (DEST / "original.sfo").write_bytes(data)
        (DEST / "test.en.sfo").write_bytes(result)
        require((DEST / "test.en.sfo").read_bytes() == result, "Disk verification failed")
        if not working.exists():
            with working.open("x", encoding="utf-8") as f:
                json.dump(bilingual, f, ensure_ascii=False, indent=2)
                f.write("\n")
    else:
        print("Dry run. No files written.")


if __name__ == "__main__":
    main()
