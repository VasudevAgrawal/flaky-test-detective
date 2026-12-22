import argparse, json, os, re, shlex, subprocess, sys, time
from datetime import datetime

STATE_FILE, LOG_FILE, REPORT_FILE = "state.json", "night.log", "morning-report.md"
TEST_FILE = "demo/test_shop.py"
TEST_ID_RE = re.compile(r"^test_[A-Za-z0-9_]+$")
MAX_QUOTA_WAITS = 12


def log(msg):
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_state():
    state = {"fixed": [], "gave_up": [], "reasons": {}}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                state.update(json.load(f))
        except json.JSONDecodeError:
            pass
    return state


def save_state(state):
    with open(STATE_FILE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    os.replace(STATE_FILE + ".tmp", STATE_FILE)


def quota_wait(text):
    if "RESOURCE_EXHAUSTED" not in text and "429" not in text:
        return None
    secs = 60
    m = re.search(r"retry in (?:(\d+)h)?(?:(\d+)m)?(?:([\d.]+)s)?", text)
    if m and any(m.groups()):
        h, mi, s = m.groups()
        secs = int(h or 0) * 3600 + int(mi or 0) * 60 + float(s or 0)
    return int(secs) + 30


def run_tirion(prompt, dry_run):
    if dry_run:
        log("DRY-RUN: skipping Tirion")
        return True, ""
    extra = shlex.split(os.environ.get("TIRION_EXTRA_ARGS", ""))
    for _ in range(MAX_QUOTA_WAITS + 1):
        log("Running Tirion")
        try:
            r = subprocess.run(["tirion", "--prompt", prompt, "--ephemeral", "--access", "workspace",
                                "--max-model-requests", "60", "--timeout", "900", *extra],
                               capture_output=True, text=True, timeout=1000)
        except subprocess.TimeoutExpired:
            return False, "Tirion timed out"
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode == 0:
            return True, out
        wait = quota_wait(out)
        if wait is None:
            return False, out[-400:]
        log(f"Quota limit hit. Waiting {wait // 60} min, then retrying")
        time.sleep(wait)
    return False, "Quota did not recover"


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def failing_output(seed):
    r = subprocess.run([sys.executable, "-m", "pytest", TEST_FILE, f"--randomly-seed={int(seed)}",
                        "-q", "--tb=short"], capture_output=True, text=True)
    return (r.stdout or "")[-1500:]


def fix_one(test_id, seed, dry_run):
    last = "no attempt made"
    for attempt in range(1, 4):
        log(f"Attempt {attempt}/3 for {test_id}")
        prompt = (
            f"Run tests only with: python -m pytest {TEST_FILE} -q (never search the disk, never run Get-ChildItem). "
            f"The test {test_id} is flaky. Failing output with --randomly-seed={int(seed)}:\n{failing_output(seed)}\n"
            f"Find the root cause and fix it. Edit ONLY {test_id} and the code in demo/ it depends on. "
            "Do not touch other tests. Keep every original assertion's meaning: do not weaken or delete assertions, "
            "do not use assert True, skip, xfail, retry, rerun, random.seed or time.sleep. "
            "Prefer fixing the cause: inject dependencies, reset shared state with fixtures, remove order dependence. "
            "Do not run pip. Do not run git commands and do not commit."
        )
        head0 = git("rev-parse", "HEAD").stdout.strip()
        ok, out = run_tirion(prompt, dry_run)
        if dry_run:
            return False, "dry run, nothing changed"
        git("reset", "--soft", head0)
        if not ok:
            return False, f"Tirion failed: {out}"
        if not git("status", "--porcelain", "--", "demo").stdout.strip():
            last = "Tirion made no changes: " + out[-300:].replace("\n", " ")
            log(last)
            continue
        verdict = subprocess.run([sys.executable, "judge.py", TEST_FILE, test_id],
                                 capture_output=True, text=True).stdout.strip()
        if verdict.startswith("PASS"):
            git("add", "demo")
            git("commit", "-m", f"Fix {test_id}: {verdict}")
            log(f"FIXED {test_id}: {verdict}")
            return True, verdict
        last = verdict or "Judge printed nothing"
        log(f"Judge rejected attempt {attempt}: {last}")
        git("checkout", "--", "demo")
        git("clean", "-fd", "--", "demo")
    return False, last


def write_report(state):
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(f"# Morning Report ({datetime.now():%Y-%m-%d %H:%M})\n\n## Fixed\n")
        for t in state["fixed"]:
            f.write(f"- {t}: {state['reasons'].get(t, '')}\n")
        f.write("\n## Gave up\n")
        for t in state["gave_up"]:
            f.write(f"- {t}: {state['reasons'].get(t, '')}\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--only")
    args = parser.parse_args()

    if not os.path.exists("flaky.json"):
        sys.exit("ERROR: flaky.json not found. Run: python hunter.py")
    with open("flaky.json", encoding="utf-8") as f:
        flaky = json.load(f)
    tests = [t for t in flaky if TEST_ID_RE.match(t)]
    if args.only:
        if args.only not in tests:
            sys.exit(f"ERROR: {args.only} is not a valid test listed in flaky.json")
        tests = [args.only]

    state = load_state()
    pending = [t for t in tests if t not in state["fixed"] and t not in state["gave_up"]]
    if not pending:
        log("Nothing to do. Delete state.json to retry.")
    for test_id in pending:
        log(f"Working on {test_id}")
        fixed, reason = fix_one(test_id, flaky[test_id].get("fail_seed", 0), args.dry_run)
        if args.dry_run:
            continue
        state["fixed" if fixed else "gave_up"].append(test_id)
        state["reasons"][test_id] = reason
        save_state(state)
    if not args.dry_run:
        write_report(state)
        log("Done. See morning-report.md")


if __name__ == "__main__":
    main()
