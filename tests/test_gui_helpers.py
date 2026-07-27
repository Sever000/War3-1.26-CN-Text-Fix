from pathlib import Path
import tempfile
import unittest

from war3_cn_text_fix.gui import backup_path_for, detect_game_dll, state_to_text


class GuiHelperTests(unittest.TestCase):
    def test_detect_game_dll_in_candidate_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            expected = root / "Game.dll"
            expected.write_bytes(b"fixture")
            detected = detect_game_dll([root])
            self.assertIsNotNone(detected)
            self.assertTrue(detected.samefile(expected))

    def test_detect_game_dll_returns_none(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertIsNone(detect_game_dll([Path(temp)]))

    def test_state_text_for_unknown_hash(self):
        text = state_to_text("unsupported-hash:ABC123")
        self.assertIn("版本校验未通过", text)
        self.assertIn("ABC123", text)

    def test_backup_path(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Game.dll"
            self.assertEqual(backup_path_for(path).name, "Game.dll.war3-cn-text-fix.bak")


if __name__ == "__main__":
    unittest.main()
