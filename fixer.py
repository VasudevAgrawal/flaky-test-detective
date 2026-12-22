import argparse
import json
import subprocess
import os
import time
from datetime import datetime

STATE_FILE = "state.json"
NIGHT_LOG = "night.log"
MORNING_REPORT = "morning-report.md"

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(NIGHT_LOG, "a") as f:
        f.write(f"[{timestamp}] {message}\n")

def run_tirion(prompt, dry_run=False):
    if dry_run:
        log(f"DRY-RUN: Skipping tirion prompt: {prompt}")
        return True
    
    log(f"Running tirion: {prompt}")
    # Using --prompt to run headlessly
    cmd = ["tirion", "--prompt", prompt, "--ephemeral"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        log(f"Tirion error: {result.stderr}")
        return False
    return True

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {"fixed": [], "gave_up": [], "pending": []}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--only", type=str)
    args = parser.parse_args()

    state = load_state()
    
    # Load flaky.json if not already in state
    if not state["pending"]:
        if os.path.exists("flaky.json"):
            with open("flaky.json", "r") as f:
                flaky = json.load(f)
                tests = list(flaky.keys())
                if args.only:
                    tests = [t for t in tests if t == args.only]
                state["pending"] = tests
        save_state(state)

    while state["pending"]:
        test_id = state["pending"][0]
        test_file = "demo/test_shop.py"
        
        log(f"Attempting to fix {test_id}")
        
        # 1. Gather info
        # This part requires specific implementation of gathering failing output.
        # For this skeleton, we assume a prompt that tells tirion what to do.
        
        prompt = f"Fix the flaky test {test_id} in {test_file}. It fails intermittently. Use your knowledge to find the root cause and fix the code without adding hacks like skip/xfail/retry/sleep and without removing assertions."
        
        success = False
        for attempt in range(3):
            if run_tirion(prompt, args.dry_run):
                # 3. Judge
                # Run judge.py
                judge_cmd = ["python", "judge.py", test_file, test_id]
                res = subprocess.run(judge_cmd, capture_output=True, text=True)
                if "PASS" in res.stdout:
                    log(f"Successfully fixed {test_id}")
                    # Commit
                    subprocess.run(["git", "commit", "-m", f"Fix {test_id}: {res.stdout.strip()}"])
                    success = True
                    break
                else:
                    log(f"Attempt {attempt+1} failed to fix {test_id}")
                    subprocess.run(["git", "checkout", "--", "demo"])
            else:
                break
        
        if success:
            state["fixed"].append(test_id)
        else:
            state["gave_up"].append(test_id)
        
        state["pending"].pop(0)
        save_state(state)

    # Write report
    with open(MORNING_REPORT, "w") as f:
        f.write("# Morning Report\n\n## Fixed\n")
        for t in state["fixed"]: f.write(f"- {t}\n")
        f.write("\n## Gave Up\n")
        for t in state["gave_up"]: f.write(f"- {t}\n")

if __name__ == "__main__":
    main()
