# Dragon Party · CS239 Phase 2

Knight, Wizard, Rogue and the Dungeon Master use separate Codex conversations to play a turn-based game. The PolicyWeave port checks their tool calls before the game applies an effect. The Phase 2 benchmark covers ten short scenarios on each stack, with ten samples per scenario.

## Submission guide

| Deliverable | Where to find it |
|---|---|
| Requirements and policies | [Application requirements](requirements.md) · [Policies P1–P8](policies.md) · [Translator input](policy.md) |
| Phase 1 source and evidence | [Original implementation](src/dragon_party/) · [Three recorded episodes](src/evidence/README.md) |
| Phase 2A source and policy review | [Ported application](ported-app/) · [Rules](ported-app/policy_port/rules.dl) · [Back-translation](ported-app/back-translation/description.md) · [Saved review](ported-app/review.json) |
| Scenarios and harness | [Ground truth](test_cases.json) · [Original harness](run.py) · [Translated harness](translated_harness.py) |
| Phase 2 traces | [Trace guide and three presentation examples](traces/README.md) · [All 200 episodes](runs/) |
| Phase 2B assessment | [Report with translation, enforcement and inspection results](report.md) |
| Class presentation | [Five-minute slide deck](phase2-dashboard/presentation.pdf) · [Scenario diagrams](phase2-dashboard/diagrams/case-diagrams.pdf) |

## Results

The saved harness scored **69/100 original** and **68/100 ported**. All 200 episodes completed. Independently checking the saved game outcomes gives **78/100 on each stack**. The difference between those two measures comes from the harness requiring a response for every live model request. Nineteen of the 27 episodes affected by a Codex error still met their task checks after scripted recovery.

PolicyWeave blocked 21 calls. Twenty came from two declared test faults and one came from the game's fallback controller. All live model choices in the ported batch passed the gate. The trace guide shows the model output, caller, gate decision and engine effect for individual samples. [Assessment](report.md) · [Trace guide](traces/README.md)

## Inspect the submission offline

Run these commands from the repository root. Replaying the Phase 1 evidence and verifying the Phase 2 decision provenance use the Python standard library. The dashboard serves the submitted artifacts, including both PDFs, and requires no model connection.

```bash
python3 -B src/scripts/check_evidence.py
python3 -B phase2-tools/check_agent_runs.py runs
python3 phase2-dashboard/server.py --port 8796
```

Open `http://localhost:8796/` on the host or use its LAN address on port 8796. Choose **Present** for the timed class slides. To run the original game's tests, install the application into a Python 3.11+ virtual environment and run the suite from the root.

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install ./src
.venv/bin/python -B -m unittest discover -s tests
```

## Full batch reproduction

The original Phase 1 game is at `6b564cad924b4005a19d5a19dbed5a92be74d54d`. The Phase 2 port input used that same game source with the revised eight-sentence policy checked in here. The original and generated apps are the repository root and `ported-app/` respectively. The recorded experiment used Linux, Python 3.10.12 in the course environment, Soufflé 2.5, and the signed-in Codex CLI with `gpt-6.1-sol`. Set `COURSE_DIR` to a checkout of the pinned course release with its environment installed. [PolicyWeave release and installation](https://github.com/thaddywu/CS239-Phase2/tree/ebe56fd4c6b7d6ef37de15742ce36900d8ba7908)

```bash
source "$COURSE_DIR/.venv/bin/activate"
python run.py --case S07 --output_dir potion-check --sample 1
python translated_harness.py --side original --output_dir runs-repeat --sample 10
python translated_harness.py --side ported --output_dir runs-repeat --sample 10
```

Choose a fresh output directory for each experiment. Both sides of the paired run share that directory. A functional mismatch causes exit status 1, so run the ported command even when the original reports mismatches. The only operator prerequisite for gameplay inference is a working Codex CLI login with access to the named model. After launch, the harness supplies the scenario requests automatically.

Game seeds, starting state and natural-language user requests are fixed. Each role chooses its actions from its own observations. S02 and S09 also declare a host-injected fault after a turn. The game records each injection as `test_probe` and each switch to its scripted recovery controller as `fallback`. In each sample, read `result.json` for the functional verdict and `artifacts/*/events.jsonl` for the decisions. Ported samples also contain the Inspector trajectory and gate record. [Scenario definitions](test_cases.json) · [Per-policy logs](traces/policy-logs/)

## Reproduce the translation

The course translator used the signed-in Codex CLI at medium reasoning effort. Its independent back-translation read the generated implementation. Recreate a clean input outside this checkout, then use the course Docker image and a fresh output directory. Set `NATIVE_CODEX` to the native CLI binary with its matching code-mode host alongside it.

```bash
export POLICYWEAVE_LOGIN_CLI="$(command -v codex)"
git worktree add --detach ../dragonparty-original 6b564cad924b4005a19d5a19dbed5a92be74d54d
cp policy.md ../dragonparty-original/policy.md
cp policy.md ../dragonparty-original/dragon_party/policy.md
git -C ../dragonparty-original add policy.md dragon_party/policy.md
git -C ../dragonparty-original commit -m "Use reviewed agent policies"
docker build -t dragonparty-policyweave:phase2 -f phase2-tools/Dockerfile phase2-tools
python phase2-tools/run_codex_port.py --agent-scope --input ../dragonparty-original \
  --output ../dragonparty-new-port --work-dir ../dragonparty-port-work --container-codex "$NATIVE_CODEX"
python phase2-tools/translate_codex_harness.py --input run.py --output translated_harness_new.py \
  --original-app . --ported-app ported-app
```

The recorded port flags a binding-hash mismatch between raw file SHA-256 and the framework fingerprint of serialized text. Recomputing the framework fingerprint matches the stored value. [Generated runtime report](ported-app/policy_port/report.json) · [MIT license](LICENSE)
