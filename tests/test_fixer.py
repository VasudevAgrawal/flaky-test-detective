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

    def test_state_load_save(self):
        # We need to monkeypatch the STATE_FILE path in fixer.py to point to temp file
        import fixer
        original_state_file = fixer.STATE_FILE
        fixer.STATE_FILE = self.state_file
        
        state = {"pending": ["t1"], "fixed": [], "gave_up": []}
        save_state(state)
        loaded = load_state()
        self.assertEqual(loaded, state)
        
        fixer.STATE_FILE = original_state_file

if __name__ == "__main__":
    unittest.main()
