from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent import tools


class ToolsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._original_root = tools.PROJECT_ROOT
        tools.PROJECT_ROOT = Path(self._tmp.name).resolve()

    def tearDown(self) -> None:
        tools.PROJECT_ROOT = self._original_root
        self._tmp.cleanup()

    def test_safe_path_rejects_parent_escape(self) -> None:
        with self.assertRaises(ValueError):
            tools.safe_path_for_project("../escape.txt")

    def test_write_and_read_file(self) -> None:
        write_result = tools.write_file.run(
            {"path": "src/app.py", "content": "print('ok')\n"}
        )
        self.assertIn("WROTE:src/app.py", write_result)

        content = tools.read_file.run({"path": "src/app.py"})
        self.assertEqual("print('ok')\n", content)

    def test_list_files(self) -> None:
        tools.write_file.run({"path": "a.txt", "content": "one"})
        tools.write_file.run({"path": "nested/b.txt", "content": "two"})

        output = tools.list_files.run({"directory": "."})
        self.assertIn("a.txt", output)
        self.assertIn("nested/b.txt", output)


if __name__ == "__main__":
    unittest.main()
