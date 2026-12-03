# Dragon Party · CS239 Phase 2

Four agents play a turn-based game. The assessment compares the original game with a PolicyWeave port across ten scenarios and ten samples per scenario on each stack. Both met the requested outcome in **78 of 100** saved episodes. The port intercepted **21 calls** before execution. Twenty came from declared test probes and one came from the fallback controller.

| Assignment deliverable | Start here |
|---|---|
| Requirements and policies | [Requirements](requirements.md) · [Policies P1–P8](policies.md) · [Identical translator input](policy.md) |
| Phase 1 source and traces | [Game source](src/dragon_party/) · [Three verified Phase 1 recordings](src/evidence/README.md) |
| Phase 2A source and rules | [Generated application](ported-app/) · [Datalog rules](ported-app/policy_port/rules.dl) · [English back-translation](ported-app/back-translation/description.md) · [Exported review](ported-app/review.json) |
| Phase 2A tests and traces | [Ten ground-truth scenarios](test_cases.json) · [Source harness](run.py) · [Generated harness](translated_harness.py) · [All 200 samples](runs/) |
| Phase 2B assessment | [Translation summary](report.md#section-4--translation-summary) · [Enforcement summary](report.md#section-4--enforcement-summary) · [Qualitative results](report.md#section-5--qualitative-results) |
| Trace guide | [One compliant and two intercepted runs](traces/README.md#three-presentation-traces) · [All ten scenarios and policy IDs](traces/README.md#all-ten-scenarios) |

The [ground-truth audit](report.md#expected-outcome-audit) compares the ten scenario definitions with the checks and recorded outcomes. The [frozen live benchmark](https://github.com/ahjcgit/cs239_dragon_party_AlexChang/tree/phase2-live-benchmark) preserves the original 200 recordings and assessment.

## Verify the submission offline

From the repository root, these checks replay the Phase 1 evidence, verify agent decision provenance and compare the 200 submitted verdicts with the saved game state and events.

```sh
python3 -B src/scripts/check_evidence.py
python3 -B phase2-tools/check_agent_runs.py runs
python3 -B phase2-tools/verify_scores.py
```

## Reproduce the paired benchmark

The original game is commit `6b564cad924b4005a19d5a19dbed5a92be74d54d`. Its source is in `src/`. The translator received the reviewed eight-sentence policy and used the agent tool calls as the enforcement boundary. The generated copy is in `ported-app/`. The experiment ran on Linux with Python 3.10.12, Soufflé 2.5 and a signed-in Codex CLI using `gpt-6.1-sol`. Activate the pinned course environment with Soufflé and Codex on your path. [Course release and installation](https://github.com/thaddywu/CS239-Phase2/tree/ebe56fd4c6b7d6ef37de15742ce36900d8ba7908) · [Translation and harness tooling](phase2-tools/)

```sh
source "$COURSE_DIR/.venv/bin/activate"
python run.py --case S07 --output_dir single-scenario --sample 1
python translated_harness.py --side original --output_dir repeat --sample 10
python translated_harness.py --side ported --output_dir repeat --sample 10
```

Set `COURSE_DIR` to the pinned course checkout. Choose a fresh output directory for each batch and run both side commands even if one exits with a task mismatch. Starting states, seeds, user prompts and declared faults come from the fixtures. After Codex login the harness needs no manual gameplay inputs. Agent decisions can vary between runs. Open a submitted `runs/Sxx/ported/sample-n/trajectory.jsonl` with the course Inspector.

The submitted `result.json` files use the functional scoring rule in the PDF. Nineteen verdicts changed when the same 200 recordings were regraded. The original execution manifests and trajectories retain their execution-time verdicts. The [assessment](report.md) explains both sets of counts. [MIT license](LICENSE)
