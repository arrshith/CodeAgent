from __future__ import annotations

import unittest

from pydantic import ValidationError

from agent.states import ImplementationTask


class StatesValidationTestCase(unittest.TestCase):
    def test_accepts_relative_filepath(self) -> None:
        task = ImplementationTask(filepath="src/main.py", task_description="Create entrypoint")
        self.assertEqual("src/main.py", task.filepath)

    def test_rejects_parent_traversal(self) -> None:
        with self.assertRaises(ValidationError):
            ImplementationTask(filepath="../etc/passwd", task_description="Bad path")


if __name__ == "__main__":
    unittest.main()
