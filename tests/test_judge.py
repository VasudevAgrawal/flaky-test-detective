import os
import sys
import shutil
import tempfile
import json
import subprocess
import unittest
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from judge import run_test_file

class TestJudge(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.test_dir, "test_target.py")
        with open(self.test_file, "w") as f:
            f.write("def test_ok():\n    assert True\n\ndef test_fail():\n    assert False\n")

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_run_test_file_pass(self):
        # We only run 5 times for speed in unit tests
        results = run_test_file(self.test_file, "test_ok", runs=5)
        self.assertEqual(results["passed"], 5)
        self.assertEqual(results["failed"], 0)

    def test_run_test_file_fail(self):
        results = run_test_file(self.test_file, "test_fail", runs=5)
        self.assertEqual(results["passed"], 0)
        self.assertEqual(results["failed"], 5)

if __name__ == "__main__":
    unittest.main()
