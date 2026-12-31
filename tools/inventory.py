"""Read-only census of a supplied Vita app tree or ZIP. No unpacking."""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
from zipfile import ZipFile

from kbo import ROOT, TITLE, WORK, extract, require, sha

SFO = "sce_sys/param.sfo"
TYPES = {
    "executable": "suprx self elf",
    "text_candidate": "txt csv xml json ini dat scp scr scn mes spt lua tsv",
    "texture_candidate": "png gxt gxm jpg dds bmp gim gtf tga",
    "font_candidate": "ttf otf fnt pgf bmf",
    "movie_candidate": "mp4 usm psmf bik m2v",
    "audio_candidate": "wav at9 acb awb adx hca ogg",
    "container_candidate": "cpk arc pak pac pck zip afs psarc",
}


@contextmanager
def members(path):
    if path.is_dir():
        files = {f.relative_to(path).as_posix(): f for f in path.rglob("*") if f.is_file()}
        yield files.keys(), lambda name: files[name].open("rb")
    else:
        with ZipFile(path) as z:
            yield [i.filename for i in z.infolist() if not i.is_dir()], z.open


def inventory(path):
    with members(path) as (names, open_entry):
        matches = [name for name in names if name.lower() == SFO or name.lower().endswith("/" + SFO)]
        require(len(matches) == 1, "Supply a single app tree with sce_sys/param.sfo")
        sfo = matches[0]
        prefix = sfo[:-len(SFO)]
        with open_entry(sfo) as f:
            data = f.read(65537)
        require(len(data) <= 65536, "Unexpected SFO length")
        extract(data)  # Require the project title, content and revision.
        rows = {}
        seen = set()
        for name in sorted(names):
            if not name.startswith(prefix):
                continue
            relative = name[len(prefix):]
            key = relative.casefold()
            require(key not in seen and ".." not in PurePosixPath(relative).parts
                    and "\\" not in relative and not relative.startswith("/"), "Ambiguous file path")
            seen.add(key)
            if key.startswith(("sce_sys/package/", "sce_pfs/")):
                continue
            with open_entry(name) as f:
                head = f.read(16)
                size = len(head)
                checksum = sha256(head)
                for block in iter(lambda: f.read(1024 * 1024), b""):
                    size += len(block)
                    checksum.update(block)
                digest = checksum.hexdigest()
            ext = PurePosixPath(key).suffix[1:]
            category = next((k for k, v in TYPES.items() if ext in v.split()), "unknown")
            if key == SFO:
                category = "metadata"
            elif key == "eboot.bin":
                category = "executable"
            elif key.endswith("_info.psb.m") and head.startswith(b"mdf\0"):
                category = "mdf_index"
            elif key.endswith("_body.bin") and head[:4] in (b"PSB\0", b"mdf\0"):
                category = "psb_body" if head[:4] == b"PSB\0" else "mdf_body"
            elif ext == "trp":
                category = "trophies"
            elif head.startswith((b"CPK ", b"PSAR", b"PK\x03\x04")):
                category = "container_candidate"
            rows[relative] = dict(bytes=size, sha256=digest, category=category)
        return dict(title_id=TITLE, app_ver="01.00", sfo_sha256=sha(data),
                    eboot_present="eboot.bin" in seen, files=rows)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("app", type=Path, nargs="?", default=ROOT / "incoming" / TITLE)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    if not args.app.exists():
        cli.error(f"Missing app tree or ZIP at {args.app}")
    result = inventory(args.app)
    files = result["files"]
    print(TITLE, "files", len(files), "eboot present", result["eboot_present"])
    for name in sorted(files, key=lambda x: -files[x]["bytes"])[:10]:
        print(ascii(name), files[name]["category"], files[name]["bytes"])
    output = WORK / "source" / "inventory.json"
    if args.write:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print("Saved", output)
    else:
        print("Dry run. No files written.")


if __name__ == "__main__":
    main()
