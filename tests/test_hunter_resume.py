import json
import os
import sys
import tempfile
import unittest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from hunter import update_flaky_json


class TestHunterResume(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)

    def test_resume_totals(self):
        with open("results.jsonl", "w") as f:
            f.write(json.dumps({"seed": 0, "passed": ["t1"], "failed": ["t2"]}) + "\n")
            f.write(json.dumps({"seed": 1, "passed": [], "failed": ["t1", "t2"]}) + "\n")

        update_flaky_json()

        with open("flaky.json") as f:
            data = json.load(f)

        self.assertEqual(data["t1"]["passed"], 1)
        self.assertEqual(data["t1"]["failed"], 1)
        self.assertNotIn("t2", data)


if __name__ == "__main__":
    unittest.main()
