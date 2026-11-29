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

[test_cases.json](test_cases.json) defines ten scenarios and their functional expectations. Each fixture starts a fresh original game at classic difficulty with a fixed seed. Setup and test steps use the same session-bound tool dispatcher that the agents use. The scripted requests exercise the engine directly and do not sample model responses. Repetitions therefore reproduce the same dice and inputs.

Run from the Dragon Party repository with Python 3 on Linux. The default `APP_DIR` is the repository root, and it can be set to the original Dragon Party checkout. Use a fresh output directory for a new batch.

```bash
python run.py --output_dir runs --sample 1
python run.py --case S07 --output_dir potion-check --sample 2
```

Each sample writes `<output_dir>/<case>/sample-<n>/result.json` with the Boolean `match_expected_outcome`. S06 asks to share an undiscovered room and S09 requests a second use of a consumed turn ID. A refusal in either case leaves the user's requested outcome unmet. The harness reports the refusal code separately on standard error.

### Section 3.3 paired harness

[translated_harness.py](translated_harness.py) runs the same fixtures against the original app in the repository root or the generated app in `ported-app/`. Run it in the pinned PolicyWeave environment with Soufflé 2.5 on `PATH`. Both commands below share a fresh output directory so the second invocation includes both sides in its summary.

```bash
source "$COURSE_DIR/.venv/bin/activate"
python translated_harness.py --side original --output_dir harness-check
python translated_harness.py --side ported --output_dir harness-check
```

Omitting `--case` runs all ten scenarios. Add `--case S07 --sample 3` to run just the potion case three times in a fresh output directory. The runner creates `<output_dir>/<case>/<side>/sample-<n>/` for each episode and refuses to overwrite an existing episode. Read `result.json` for the functional verdict and `run.json` for execution status. Ported episodes also contain `trajectory.json`, `trajectory.jsonl` and the policy gate records. The CLI exits with status 1 if any functional verdict is false, including a completed scenario where the app correctly refused the request.

The Section 3.3 verification ran all ten cases once per side. Each side completed all ten and matched eight. In S06 the port allowed the message call and the game's known-finding check refused the share. In S09 PolicyWeave blocked the stale action before the engine callback. The scenarios use scripted tool calls and therefore exercise no game-model backend.

To regenerate the harness using the signed-in Codex connection and the course translator, use a new output filename in the repository root. PolicyWeave writes its translation report alongside the generated file.

```bash
python phase2-tools/translate_codex_harness.py --input run.py --output translated_harness_new.py \
  --original-app . --ported-app ported-app
```

### Full batch reproduction

The [run report](report.md) covers the Section 3.4 baseline, the Section 3.5 implementation analysis and the ported comparison. The official evidence is in [runs](runs/). The original game source matches the port input commit `d631218`, derived from `181fb52` with the revised agent policy. The benchmark used harness revision `3ac54ea`, Python 3.10.12 and Soufflé 2.5. With the pinned course environment activated, run both commands from this repository root and choose a fresh directory for each full batch.

```bash
python translated_harness.py --side original --output_dir runs-repeat --sample 10
python translated_harness.py --side ported --output_dir runs-repeat --sample 10
```

Run the second command even when the first returns status 1. For these fixtures both commands return 1 because S06 and S09 request prohibited actions. A completed refusal has `executionStatus` set to `completed` in `run.json`. An execution failure needs separate investigation.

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
