# Dragon Party: tactical game and policy evidence

## Phase 2 translator run

The local Phase 2 branch includes the [generated application](ported-app/), [coverage and test results](ported-app/policy_port/report.json), [independent description](ported-app/back-translation/description.md) and [student review form](ported-app/review.json). The initial enforcement translation used commit `181fb5223e41937291bf471404593804682ea55e`, prepared from Phase 1 commit `6b564cad924b4005a19d5a19dbed5a92be74d54d` by copying the submitted policy to the repository root. The agentic port ran on November 28, 2026. [Pinned CS239 release](https://github.com/thaddywu/CS239-Phase2/tree/ebe56fd4c6b7d6ef37de15742ce36900d8ba7908)

The signed-in Codex CLI supplied inference (`gpt-6.1-sol`, medium reasoning). The [transport adapter](phase2-tools/run_codex_port.py) connects the course Python port workflow to that CLI. Planning uses structured CLI responses. During coding, the CLI selects tool calls for the course's Docker client to execute. The course framework performs source validation, rule compilation, callback checks, independent back-translation and alignment. This run used Codex 0.167.2, Soufflé 2.5 and the course batch image with Flask 3.1.3.

Nine port tests passed, including applied and blocked callbacks, and the original three submitted evidence files replayed successfully. The generated report identifies a regression in exact replay of fresh refusals because request IDs change. Presenter authentication also remains optional in the normal launcher. The current review uses the revised [policy](policy.md) from commit `fd11591`. PolicyWeave independently reads the existing implementation and aligns its checks to eight sentences, one for each of P1–P8. A sentence can link to several checks.

### Reproduce the initial enforcement translation

Run the course installer in its pinned checkout first. Set `COURSE_DIR` to that checkout and `NATIVE_CODEX` to the native Codex 0.167.2 executable with its matching `codex-code-mode-host` in the same directory. Set `POLICYWEAVE_LOGIN_CLI` to the absolute path of the signed-in demo CLI before activating the course environment. Start in the Dragon Party repository root. Use fresh work and output directories for a new run.

```bash
export POLICYWEAVE_LOGIN_CLI="$(command -v codex)"
source "$COURSE_DIR/.venv/bin/activate"
"$POLICYWEAVE_LOGIN_CLI" login status
git worktree add --detach ../dragonparty-original 181fb5223e41937291bf471404593804682ea55e
docker build -t dragonparty-policyweave:phase2 -f phase2-tools/Dockerfile phase2-tools
python phase2-tools/run_codex_port.py --input ../dragonparty-original \
  --output ../dragonparty-new-port --work-dir ../dragonparty-port-work \
  --container-codex "$NATIVE_CODEX"
```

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
