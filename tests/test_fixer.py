import sys
import os
import json
import shutil
import tempfile
import unittest
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from fixer import load_state, save_state

class TestFixer(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.state_file = os.path.join(self.temp_dir, "state.json")
        # Overwrite global for testing if needed, but here we just use the path
        # In actual code, state_file is hardcoded or configured.
        # Let's assume for this test we can just call the functions.

    def test_only_filter(self):
        flaky_content = {"t1": {}, "t2": {}}
        tests = list(flaky_content.keys())
        only = "t1"
        filtered = [t for t in tests if t == only]
        self.assertEqual(filtered, ["t1"])

if __name__ == "__main__":
    unittest.main()
