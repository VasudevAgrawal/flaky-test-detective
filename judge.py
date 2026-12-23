import argparse, ast, json, os, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter

CHEATS = re.compile(r"mark\.(skip|xfail|flaky)|pytest\.(skip|xfail)|reruns|@retry|random\.seed|time\.sleep|assert\s+(True|1)\b")


def run_test_file(test_file, test_id, runs=100):
    results = {"passed": 0, "failed": 0, "skipped": 0, "missing": 0}
    with tempfile.TemporaryDirectory() as tmp:
        for seed in range(runs):
            xml = os.path.join(tmp, f"{seed}.xml")
            subprocess.run([sys.executable, "-m", "pytest", test_file,
                            f"--randomly-seed={seed}", f"--junitxml={xml}"],
                           capture_output=True, check=False)
            cases = ET.parse(xml).findall(".//testcase") if os.path.exists(xml) else []
            found = [c for c in cases if c.get("name") == test_id]
            tags = {child.tag for c in found for child in c}
            if not found:
                results["missing"] += 1
            elif tags & {"failure", "error"}:
                results["failed"] += 1
            elif "skipped" in tags:
                results["skipped"] += 1
            else:
                results["passed"] += 1
    return results


def asserts_in(source, test_id):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef) and node.name == test_id:
            return Counter(ast.dump(n) for n in ast.walk(node) if isinstance(n, ast.Assert))
    return None


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def find_cheat(test_file, test_id):
    path = test_file.replace("\\", "/")
    with open(test_file) as f:
        new = asserts_in(f.read(), test_id)
    old = asserts_in(git("show", f"HEAD:./{path}"), test_id)
    if new is None:
        return "Test was deleted or renamed"
    if old and sum(new.values()) < sum(old.values()):
        return "An assertion was removed"
    if any(k.startswith("Assert(test=Constant(") for k in new):
        return "A constant assertion (assert True) was added"
    old_src = git("show", f"HEAD:./{path}")
    with open(test_file) as f:
        new_src = f.read()
    def bodies(src):
        return {n.name: ast.dump(n) for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef)}
    old_b, new_b = bodies(old_src), bodies(new_src)
    for name, dumped in old_b.items():
        if name.startswith("test_") and name != test_id and new_b.get(name) != dumped:
            return f"Unrelated test was changed: {name}"
    for line in git("diff", "HEAD", "--", os.path.dirname(path) or ".").splitlines():
        if line.startswith("+") and CHEATS.search(line):
            return f"Forbidden shortcut added: {line[1:].strip()}"
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("test_file")
    parser.add_argument("test_id")
    args = parser.parse_args()

    reason = find_cheat(args.test_file, args.test_id)
    status = "FAIL"
    if not reason:
        results = run_test_file(args.test_file, args.test_id)
        status = "PASS" if results["passed"] == 100 else "FAIL"
        reason = str(results)
    with open("verdict.json", "w") as f:
        json.dump({"test": args.test_id, "status": status, "reason": reason}, f, indent=2)
    print(status, reason)


if __name__ == "__main__":
    main()
