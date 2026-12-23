# Flaky Test Detective

An overnight crew of four AI agents that finds, fixes and verifies flaky tests while you sleep.
Built for the WeMakeDevs Night Shift hackathon with **Tirion** (coding agent), **Omega** (agent framework) and **SonarQube Cloud** (quality gate).

## How it works
| Agent | Job |
|---|---|
| Hunter | `hunter.py` runs the test suite 100 times with different random seeds and writes `flaky.json` (resumable). |
| Detective | An Omega agent that reads `flaky.json` and notes the likely cause of each flaky test. |
| Fixer | `fixer.py` asks headless Tirion to fix one flaky test at a time (3 attempts each). |
| Judge | `judge.py` accepts a fix only if the test passes 100 reruns and nothing looks like cheating. |
| Reporter | An Omega agent that writes a summary into `morning-report.md`. |

The Omega team (`night_shift/night-shift.mjs`) runs a full cycle every 30 minutes for 6 hours.

## The Judge rejects cheats
`assert True`, `skip`/`xfail`/retry decorators, `random.seed`, `time.sleep`, removed or weakened assertions, and edits to other tests. During our run Tirion tried several of these and the Judge refused them (see the log).

## Run it
```bash
npm install
python -m pip install pytest pytest-randomly
set GEMINI_API_KEY=your-key      # PowerShell: $env:GEMINI_API_KEY = "your-key"
set GOOGLE_API_KEY=your-key
npm run night-shift
```
Pull-the-plug test: press Ctrl+C mid-cycle and run `npm run night-shift` again. It logs `RESUMED from checkpoint` and keeps the original 6-hour clock (checkpoint in `night_shift/checkpoint.json`; the Hunter also resumes from `results.jsonl`).

## Honest notes
- The flaky tests in `demo/` are **planted on purpose**. `demo/` is excluded from SonarQube analysis.
- The 6-hour unattended run log is in `logs/night-shift-run.log`, and the report in `logs/morning-report.md`. Neither was edited.
- Part of the code was written with Tirion, and some of it with help from another AI assistant.
- The free Gemini tier has a small daily quota, so the Fixer waits and retries when it hits the limit.

MIT licensed.
