import subprocess
import re
from collections import defaultdict

test_failures = defaultdict(int)

for i in range(20):
    result = subprocess.run(["python", "-m", "pytest", "demo/test_shop.py", "--tb=no"], capture_output=True, text=True)
    for line in result.stdout.splitlines():
        match = re.search(r"FAILED (.*?) -", line)
        if match:
            test_failures[match.group(1)] += 1

print("Failure counts over 20 runs:")
for test, count in test_failures.items():
    print(f"{test}: {count}")
