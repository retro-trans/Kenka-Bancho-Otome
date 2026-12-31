import json
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile

from inventory import inventory
from kbo import PKG, TRANSLATION, WORK, extract, parse, rebuild, source, sha


class ProjectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = source(PKG)
        cls.rows = extract(cls.data)
        cls.targets = json.loads(TRANSLATION.read_text(encoding="utf-8"))

    def test_roundtrip(self):
        self.assertEqual(rebuild(self.data, [dict(x, en=x["jp"]) for x in self.rows]), self.data)
        new = rebuild(self.data, self.targets)
        self.assertEqual([x["jp"] for x in extract(new)], [x["en"] for x in self.targets])
        positions = set()
        for name in ("STITLE", "TITLE"):
            _, size, start, cap = parse(self.data)[name]
            positions.update(range(size, size + 4))
            positions.update(range(start, start + cap))
        self.assertTrue(all(i in positions or a == b for i, (a, b) in enumerate(zip(new, self.data))))

    def test_invalid_translation(self):
        for edit in ({"en": "x"*52}, {"en": "a\0b"}, {"source_sha256": "old"}, {"en": ""}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                rebuild(self.data, [dict(self.targets[0], **edit), self.targets[1]])
        for invalid in (self.targets[:1], self.targets * 2):
            with self.assertRaises(ValueError):
                rebuild(self.data, invalid)

    def test_invalid_offset(self):
        damaged = bytearray(self.data)
        struct.pack_into("<I", damaged, 20 + 12, len(damaged))
        with self.assertRaises(ValueError):
            parse(damaged)

    def test_wrong_title(self):
        with self.assertRaises(ValueError):
            extract(self.data.replace(b"PCSG00829", b"PCSG01241"))

    def test_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            app = root / "app"
            members = {"sce_sys/param.sfo": self.data, "data.dat": b"CPK " + bytes(40),
                       "font.fnt": b"example", "sce_sys/package/test": b"excluded"}
            archive = root / "fixture.zip"
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
                for name, payload in members.items():
                    z.writestr("app/" + name, payload)
                    (app / name).parent.mkdir(exist_ok=True, parents=True)
                    (app / name).write_bytes(payload)
            result = inventory(app)
            self.assertEqual(result, inventory(archive))
            self.assertEqual(len(result["files"]), 3)
            self.assertEqual(result["files"]["data.dat"], dict(category="container_candidate",
                             bytes=44, sha256=sha(members["data.dat"])))
            self.assertFalse(result["eboot_present"])

    def test_glossary(self):
        g = json.loads((WORK / "glossary/kenka.json").read_text(encoding="utf-8"))
        entries = g["characters"] + g["terms"]
        self.assertEqual(len(entries), len({r["jp"] for r in entries}))
        for row in entries:
            self.assertTrue(row["en"] and row["refs"] and set(row["refs"]) <= g["references"].keys())
        self.assertTrue(all(x["en"] == g["terms"][0]["en"] for x in self.targets))


if __name__ == "__main__":
    unittest.main(verbosity=2)
