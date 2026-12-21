import argparse
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

RESULTS_FILE = "results.jsonl"
FLAKY_FILE = "flaky.json"
XML_FILE = "results.xml"


def run_tests(seed):
    if os.path.exists(XML_FILE):
        os.remove(XML_FILE)
    cmd = [sys.executable, "-m", "pytest", "demo/test_shop.py",
           f"--randomly-seed={seed}", f"--junitxml={XML_FILE}"]
    subprocess.run(cmd, capture_output=True, check=False)

    passed, failed = [], []
    for case in ET.parse(XML_FILE).findall(".//testcase"):
        if case.find("skipped") is not None:
            continue
        broken = case.find("failure") is not None or case.find("error") is not None
        (failed if broken else passed).append(case.get("name"))
    os.remove(XML_FILE)
    return passed, failed


def load_results():
    results = {}
    if os.path.exists(RESULTS_FILE):
        with open(RESULTS_FILE) as f:
            for line in f:
                try:
                    data = json.loads(line)
                    results[data["seed"]] = data
                except (json.JSONDecodeError, KeyError):
                    continue
    return results


def update_flaky_json():
    totals = {}
    for seed, data in load_results().items():
        for outcome in ("passed", "failed"):
            for name in data[outcome]:
                entry = totals.setdefault(name, {"passed": 0, "failed": 0, "fail_seed": None})
                entry[outcome] += 1
                if outcome == "failed":
                    entry["fail_seed"] = seed
    flaky = {n: e for n, e in totals.items() if e["passed"] and e["failed"]}
    with open(FLAKY_FILE, "w") as f:
        json.dump(flaky, f, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=100)
    args = parser.parse_args()

    finished = load_results()
    for seed in range(args.runs):
        if seed in finished:
            continue
        passed, failed = run_tests(seed)
        with open(RESULTS_FILE, "a") as f:
            f.write("\n" + json.dumps({"seed": seed, "passed": passed, "failed": failed}) + "\n")
        print(f"run {seed + 1}/{args.runs}: {len(failed)} failed", flush=True)

    update_flaky_json()


if __name__ == "__main__":
    main()
