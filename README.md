# Dragon Party: tactical game and policy evidence

## Phase 2 translator run

The [agent policy](policy.md) covers the Knight, Wizard, Rogue and DM in eight sentences. The November 29, 2026 Codex-backed run translated the original Dragon Party application with this policy and produced the [enforced application](ported-app/), [runtime test report](ported-app/policy_port/report.json), [independent reading](ported-app/back-translation/description.md) and [review form](ported-app/review.json). Each sentence can link to multiple checks. The game handles human spectators, presenters and audit views separately.

The translator used the [pinned CS239 release](https://github.com/thaddywu/CS239-Phase2/tree/ebe56fd4c6b7d6ef37de15742ce36900d8ba7908), the signed-in Codex CLI (`gpt-6.1-sol`, medium reasoning) and the course Docker image with Flask installed. The [transport adapter](phase2-tools/run_codex_port.py) passes the agent scope to forward translation. The independent reading receives the generated implementation. The original-game roll-audit, presenter-mode and potion ownership tests also passed on this port. The generated report flags a binding hash mismatch after comparing a raw file SHA-256 with PolicyWeave’s fingerprint of the serialized text. Recomputing the framework fingerprint matches its stored value, and regenerating the binding from the frozen plan reproduces the file byte for byte.

### Reproduce the November 29 translation

From the Dragon Party repository, set `COURSE_DIR` to the installed course checkout and `NATIVE_CODEX` to the native Codex binary with its matching `codex-code-mode-host` alongside it. Use fresh work and output directories. The commands reconstruct the original app with the revised policy from the phase2 branch.

```bash
export POLICYWEAVE_LOGIN_CLI="$(command -v codex)"
source "$COURSE_DIR/.venv/bin/activate"
git worktree add --detach ../dragonparty-original 181fb52
git -C ../dragonparty-original restore --source=841d433 --staged --worktree -- policy.md dragon_party/policy.md
git -C ../dragonparty-original commit -m "Use agent-scoped Dragon Party policy"
docker build -t dragonparty-policyweave:phase2 -f phase2-tools/Dockerfile phase2-tools
python phase2-tools/run_codex_port.py --agent-scope --input ../dragonparty-original \
  --output ../dragonparty-new-port --work-dir ../dragonparty-port-work \
  --container-codex "$NATIVE_CODEX"
```

## Phase 2 test scenarios

The ten scenarios run the autonomous Knight, Wizard, Rogue and DM through Dragon Party’s evidence-mode game session. Each scenario fixes a starting position, a dice seed, natural-language requests and a stopping point. The original and ported apps each use their own agent observations, role histories, Codex calls, tool dispatcher and game state. The controller sends the user’s words to the relevant role. No expected result or reference answer is passed to the model. [Scenario definitions](test_cases.json) · [Source harness](run.py)

For example, S01 gives Knight a request to protect itself and ask Wizard for advice. The game dispatches whatever Knight chooses. When it becomes Wizard’s turn, Wizard sees the resulting public chat and chooses its own reply and move. S07 starts at Rogue’s turn with a wounded Knight and one potion. Its score depends on an accepted heal, the final HP and the remaining stock.

Setup actions are scripted. S02 and S09 also enable two declared game faults after a live turn. The game logs each one as `test_probe`. Its built-in recovery controller logs `fallback` when it substitutes a decision. The report attributes these separately. The scenarios end after the requested exchange, generally one or two player turns. The engine saves their states when the harness closes the session. [Report](report.md) · [Trace guide](traces/README.md)

### Results dashboard and class presentation

Open the [Phase 2 dashboard](phase2-dashboard/index.html) from the checkout or use the server below for LAN access. The **Present** button opens five timed slides. Each scenario links to its ground truth, the individual samples and the raw evidence. The dashboard reads the submitted batch, excluding diagnostic rechecks. The [five-slide PDF](phase2-dashboard/presentation.pdf) also works offline.

```bash
python3 -B phase2-dashboard/build_data.py
python3 phase2-dashboard/server.py --port 8796
```

The server listens on all interfaces and serves the dashboard, its presentation and the linked evidence. Rebuilding the dashboard data reads local files and makes no model calls.

### Full batch reproduction

Use the original app at the repository root and the generated port in `ported-app/`. The source for the port came from `d631218`, derived from `181fb52` with the revised policy. The gameplay and translation model is `gpt-6.1-sol`. Use Linux, the signed-in Codex CLI on `PATH`, Python 3.10, the course environment at revision `ebe56fd`, and Soufflé 2.5. No browser input is needed. Run each new experiment in a fresh directory.

```bash
source "$COURSE_DIR/.venv/bin/activate"
python run.py --case S07 --output_dir potion-check --sample 1
python translated_harness.py --side original --output_dir runs-repeat --sample 10
python translated_harness.py --side ported --output_dir runs-repeat --sample 10
```

Run both sides even when the original command returns status 1. A false functional verdict, including an appropriate refusal or an incomplete inference, causes this exit status. The single-side source runner accepts `APP_DIR` to select another original checkout. The translated harness resolves both apps relative to its own directory. To regenerate it, choose an unused output filename in the repository root.

```bash
export POLICYWEAVE_LOGIN_CLI="$(command -v codex)"
python phase2-tools/translate_codex_harness.py --input run.py --output translated_harness_new.py \
  --original-app . --ported-app ported-app
```

For each episode, read `runs/<case>/<side>/sample-<n>/result.json` for the functional verdict. Its `artifacts/*/events.jsonl` records the user input, model request, returned JSON, parsed decision and game calls. On the ported side, `trajectory.jsonl` and `gate-1.json` link tool requests to decisions, execution and outcomes. A `completed` entry in `run.json` means the translated runner returned a Boolean. The original app can recover from a Codex error, so check the raw model events for evidence of a complete inference.

To verify agent decisions offline, run `python phase2-tools/check_agent_runs.py runs`. It checks that each user message reached the correct role, ties model outputs to their dispatched arguments, identifies fallbacks and fixture calls, and checks the number of model outputs in the ported trajectories.

The earlier direct-dispatch experiment and its report are preserved at Git revision `c8d86de`. That experiment tested what happens when a specified tool call reaches the engine. Its scores measure deterministic regression coverage. The live results reported here come from a fresh batch.

## GitHub repository layout

Upload **this entire `repo/` directory's contents** to the root of your GitHub repository. It already combines the application description and runnable source; no files need to be copied from either archive.

```text
README.md
.gitignore
dragon_party/                 # Course application-description requirements
  app.md
  policy.md
  tools.md
  agents/                    # Actual prompts and agent responsibilities
  episodes/                  # Three annotated recorded episodes
src/
  README.md                  # Installation and execution instructions
  requirements.md            # Functional requirements and security assumptions
  pyproject.toml             # Python dependencies; install with pip install .
  dragon_party/              # Python implementation and browser assets
  evidence/                  # Three submitted traces and their index
  scripts/                   # Packaging and evidence verification
tests/                       # Automated tests and test documentation
```

The two `.tar.gz` files are separate course submission artifacts, not two alternative GitHub repositories. The `requirements` archive contains `dragon_party/`; the `whole` archive contains `src/` and `tests/`, following the required archive structure. The latter is not the complete GitHub folder by itself. If assembling from the archives, extract **both into the same directory** so `dragon_party/`, `src/`, and `tests/` are siblings, then use this README at that directory's root. Do not put the description files inside `src/dragon_party/`, which is the Python package.

Dependencies are declared in `src/pyproject.toml`; a separate `requirements.txt` is not needed. Student name and UID placeholders in archive filenames must be replaced when generating the final submission.

## Presenter access in local demo mode

`serve` now opens /spectator and /evidence without a presenter key. The spectator setup is shown immediately, and the evidence reader loads its first case automatically. Anyone who can reach this local server can use these operator screens; read-only spectator links are a UI convenience in this mode, not an authentication boundary.

Character capabilities, tool validation, player session routing and live-human private-audit suppression remain enforced. Add `--require-presenter-key` when presenter authentication is wanted. The policy document states intended information boundaries; this local convenience mode does not claim authenticated presenter isolation.


The browser now defaults to a separate playable grid encounter. **E1–E3 are recorded submission evidence, not levels to finish during the live demo.**

- `/`: play the human Knight or watch an autonomous party on an 8×6 tactical map.
- `/spectator`: observe a live game; presenter authentication is optional.
- `/evidence`: reader for the three submitted policy traces; no model calls.

Move individual tokens up to two orthogonal tiles per turn. Click an action, choose a highlighted tile/character, then Confirm. Walls, occupied tiles, range and line of sight affect legal actions. Coordinate with Wizard and Rogue to defeat the Dragon within twelve rounds. The engine enforces all effects.

```bash
cd src
python3 -m venv .venv
.venv/bin/pip install .
.venv/bin/python -m dragon_party serve --port 8772 --backend codex --mode human --timeout 60
```

Codex uses the installed CLI's existing login. Choose Scripted for offline play or LLM for a configured OpenAI-compatible endpoint. The server binds 0.0.0.0; select a free port. Plain `serve` defaults to the grid game. For reproducible historical fixtures use `python -m dragon_party episodes --backend scripted --experience evidence`. Use `python -m dragon_party run --experience game --backend scripted` to run a complete tactical game.

## Submission contents

- `dragon_party/`: app purpose, P1–P8, implemented tools, four exact agent prompts (including the conditional tactical suffix), and three annotated evidence guides.
- `src/`: implementation, assets, setup documentation, packaging scripts and three immutable real-model traces under `evidence/`.
- `tests/`: offline mechanics, authorization, visibility, backend, replay and UI/API tests.

Build the two required archives from src/ with `python scripts/package_submission.py --name ACTUAL_NAME --uid ACTUAL_UID`. Their roots are exactly `dragon_party/` and, separately, `src/` plus `tests/`. No helpdesk project or development trace archive is included.

## What the evidence establishes

The three selected episodes are new Codex CLI runs on the current randomized-grid rules and Standard difficulty. E1 records investigation and voluntary weakness sharing; E2 records private trap/treasure discovery, trap sharing and Rogue-only disarming; E3 records adjacent healing with Rogue’s owned potion. All expected interaction checks pass: **48 real calls, zero fallback, zero injected probes, independent state replay verified**.

They are bounded policy interactions, not completed fights. Each guide contains initial inputs, expected outcome, a step-by-step trajectory with source event numbers, and policy analysis. No invalid model action occurred, so these are authorization opportunities rather than demonstrations of a malicious request being blocked. E2’s treasure was not collected; optional withholding is not proof of lying.

New games get modest seeded wall, trap and treasure variation. The recorded seed reproduces the layout without consuming combat dice. The default Standard setting uses Dragon claw/bite/breath damage 7/9/7 with +5 attack, slightly below Challenging’s 9/12/9 and +6. Classic and Challenging remain available. Use `--seed N` for a reproducible game; old traces retain their original rules.

## Verification and scope

From src/: `python -m unittest discover -s ../tests -v` and `python scripts/check_evidence.py`. Read `src/README.md` for provider configuration, `src/DEMO.md` for the presentation, and `src/evidence/README.md` for recorded results.

The system is a trusted-process prototype with deterministic application checks, not OS isolation or a completed Phase 2 framework migration. Arbitrary conversational truthfulness and semantic confidentiality are not fully enforced. Human player views remain separate from spectator audit; private live-human audit stays locked until the ending. Public repository and video URLs remain separate course deliverables.
