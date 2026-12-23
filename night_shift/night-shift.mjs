import { agent, createOmega, createProviderFromModel, defineTeam, tool } from "@future-agi/omega-core";
import { execFileSync } from "node:child_process";
import fs from "node:fs";

const MODEL = process.env.NIGHT_MODEL || "google:gemini-3.5-flash-lite";
const TOTAL_MS = Number(process.env.NIGHT_HOURS || 6) * 3600000;
const GAP_MS = Number(process.env.NIGHT_GAP_MIN || 30) * 60000;
const CKPT = "night_shift/checkpoint.json";

const stamp = () => new Date().toISOString().replace("T", " ").slice(0, 19);
const log = (m) => {
  const line = `[${stamp()}] ${m}`;
  console.log(line);
  fs.appendFileSync("night.log", line + "\n");
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const rm = (f) => { try { fs.rmSync(f); } catch {} };

function run(cmd, args, timeoutMs) {
  try {
    const out = execFileSync(cmd, args, { encoding: "utf8", timeout: timeoutMs, maxBuffer: 20000000 });
    return { ok: true, tail: out.slice(-600) };
  } catch (e) {
    return { ok: false, tail: String(e.stdout || e.message).slice(-600) };
  }
}

const runHunter = tool({
  name: "run_hunter",
  description: "Run the flaky-test Hunter: 100 randomly ordered test runs. Returns the end of its output.",
  inputSchema: { reason: { type: "string" } },
  execute: () => {
    log("Hunter: running 100 seeded test runs");
    rm("results.jsonl"); rm("flaky.json");
    return run("python", ["hunter.py", "--runs", "100"], 20 * 60000);
  }
});

const readFlaky = tool({
  name: "read_flaky",
  description: "Read flaky.json: each flaky test with its pass and fail counts.",
  inputSchema: { reason: { type: "string" } },
  execute: () => (fs.existsSync("flaky.json") ? JSON.parse(fs.readFileSync("flaky.json", "utf8")) : {})
});

const runFixer = tool({
  name: "run_fixer",
  description: "Run the Fixer: Tirion proposes a fix per flaky test and the Judge verifies it with 100 reruns.",
  inputSchema: { reason: { type: "string" } },
  execute: () => {
    log("Fixer: Tirion fixes, Judge verifies");
    rm("state.json");
    return run("python", ["fixer.py"], 150 * 60000);
  }
});

const writeReport = tool({
  name: "write_report",
  description: "Append a short summary of this cycle to morning-report.md.",
  inputSchema: { summary: { type: "string" } },
  execute: ({ summary }) => {
    fs.appendFileSync("morning-report.md", `\n## Cycle summary (${stamp()})\n${summary}\n`);
    log("Reporter: summary written to morning-report.md");
    return { ok: true };
  }
});

const provider = await createProviderFromModel(MODEL);
const PID = provider.id || MODEL;
const agents = [
  agent({ id: "hunter", name: "Hunter", model: PID, tools: [runHunter],
    instructions: "You MUST call run_hunter exactly once, then reply with one short sentence about the result." }),
  agent({ id: "detective", name: "Detective", model: PID, tools: [readFlaky],
    instructions: "You MUST call read_flaky once. For each flaky test write one line with its likely cause (random value, timing, shared state or test order) from its name and fail counts." }),
  agent({ id: "fixer", name: "Fixer", model: PID, tools: [runFixer],
    instructions: "You MUST call run_fixer exactly once, then reply with one short sentence about the result." }),
  agent({ id: "reporter", name: "Reporter", model: PID, tools: [writeReport],
    instructions: "You MUST call write_report once with a short summary (3 lines) of what the previous agents did." })
];

const team = defineTeam({ name: "Night shift", agents, handoff: "previous" });
const app = createOmega({ providers: [provider], agents });

const saveCkpt = (c) => fs.writeFileSync(CKPT, JSON.stringify(c, null, 2));
let ckpt = { startedAt: Date.now(), cycle: 0, running: false };
if (fs.existsSync(CKPT)) {
  try {
    const old = JSON.parse(fs.readFileSync(CKPT, "utf8"));
    if (Date.now() < old.startedAt + TOTAL_MS) {
      ckpt = old;
      log(`RESUMED from checkpoint: cycle ${ckpt.cycle}${ckpt.running ? " was interrupted, redoing it" : " finished"}, ${Math.round((ckpt.startedAt + TOTAL_MS - Date.now()) / 60000)} min left`);
      if (ckpt.running) ckpt.cycle -= 1;
    }
  } catch {}
}
saveCkpt(ckpt);
log(`Night shift started on Omega (model ${MODEL}), ${TOTAL_MS / 3600000} h total, one cycle every ${GAP_MS / 60000} min`);

while (Date.now() < ckpt.startedAt + TOTAL_MS) {
  ckpt.cycle += 1; ckpt.running = true; saveCkpt(ckpt);
  log(`Cycle ${ckpt.cycle} begins`);
  try {
    const result = await app.runWorkflow(team, `Run night shift cycle ${ckpt.cycle}.`);
    log(`Cycle ${ckpt.cycle} finished: ${result.status}`); log("DETAIL " + JSON.stringify(result, null, 1).slice(0, 1800));
  } catch (e) {
    log(`Cycle ${ckpt.cycle} error: ${String(e.message).slice(0, 300)}`);
  }
  ckpt.running = false; saveCkpt(ckpt);
  if (Date.now() + GAP_MS < ckpt.startedAt + TOTAL_MS) await sleep(GAP_MS);
  else break;
}
log("Night shift complete. See morning-report.md");

