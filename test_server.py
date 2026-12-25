import os
import tempfile
import unittest
from pathlib import Path
from server import locate, list_files, search_files, read_text, workspace_status

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.previous = os.environ.get("WORKSPACE_ROOT")
        os.environ["WORKSPACE_ROOT"] = str(self.root)
        (self.root / "hello.txt").write_text("Hello", encoding="utf-8")
        (self.root / ".env").write_text("not public", encoding="utf-8")
        (self.root / "large.txt").write_text("x" * 131073, encoding="utf-8")
        (self.root / "binary.bin").write_bytes(b"\x00")
    def tearDown(self):
        if self.previous is None:
            os.environ.pop("WORKSPACE_ROOT", None)
        else:
            os.environ["WORKSPACE_ROOT"] = self.previous
        self.temp.cleanup()
    def test_read(self):
        self.assertEqual(read_text("hello.txt")["text"], "Hello")
        self.assertTrue(workspace_status()["ready"])
    def test_traversal_and_hidden(self):
        for candidate in ("../", ".env", str(self.root)):
            with self.assertRaises(ValueError):
                locate(candidate)
    def test_search(self):
        self.assertEqual(search_files("hello")[0]["path"], "hello.txt")
        self.assertNotIn(".env", [x["path"] for x in list_files()])
    def test_bounds(self):
        for candidate in ("large.txt", "binary.bin"):
            with self.assertRaises(ValueError):
                read_text(candidate)
if __name__ == "__main__":
    unittest.main()
