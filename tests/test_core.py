from pathlib import Path
import tempfile
import unittest

from war3_cn_text_fix.core import (
    EXPECTED_SIZE,
    PATCHES,
    PatchConflictError,
    UnsupportedBuildError,
    digest,
    normalize_wts_bytes,
    patched_bytes,
)


class PatchTests(unittest.TestCase):
    def test_patch_manifest_has_non_overlapping_equal_length_replacements(self):
        occupied = set()
        for patch in PATCHES:
            self.assertEqual(len(patch.old), len(patch.new))
            for offset in range(patch.offset, patch.offset + len(patch.old)):
                self.assertNotIn(offset, occupied)
                occupied.add(offset)

    def test_rejects_wrong_size(self):
        with self.assertRaises(UnsupportedBuildError):
            patched_bytes(b"not a dll")

    def test_manifest_offsets_fit_supported_size(self):
        self.assertTrue(all(p.offset + len(p.old) <= EXPECTED_SIZE for p in PATCHES))


class WtsTests(unittest.TestCase):
    def test_adds_bom_and_crlf(self):
        raw = "STRING 1\n{\n中文帮助\n}\n".encode("utf-8")
        fixed = normalize_wts_bytes(raw)
        self.assertTrue(fixed.startswith(b"\xEF\xBB\xBF"))
        self.assertNotIn(b"\n", fixed.replace(b"\r\n", b""))
        self.assertEqual(fixed.decode("utf-8-sig"), "STRING 1\r\n{\r\n中文帮助\r\n}\r\n")

    def test_is_idempotent(self):
        raw = b"\xEF\xBB\xBFSTRING 1\r\n{\r\ntext\r\n}\r\n"
        self.assertEqual(normalize_wts_bytes(raw), raw)

    def test_rejects_non_utf8(self):
        with self.assertRaises(Exception):
            normalize_wts_bytes(b"\xff\xfe\x00")


if __name__ == "__main__":
    unittest.main()
