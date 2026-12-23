import unittest
import os
import sys
import unittest
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from hunter import run_tests

class TestHunter(unittest.TestCase):
    def test_run_tests_basic(self):
        passed, failed = run_tests(0)
        # Should have run all 6 tests from demo/test_shop.py
        self.assertEqual(len(passed) + len(failed), 8)

if __name__ == "__main__":
    unittest.main()
