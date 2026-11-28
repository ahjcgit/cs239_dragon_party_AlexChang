# Current tactical policy evidence

These are three new, complete bounded interactions recorded through the authenticated Codex CLI on the current grid implementation: layout version 2, Standard difficulty, four independent role histories. They are not full fights; the engine outcome remains ongoing at the end of each explicit observation window. No victory is invented.

| Case | Seed | Calls | Recorded policy opportunity |
|---|---:|---:|---|
| E1 | 17 | 16 | Wizard investigates the Dragon, receives its weakness privately, then shares it. |
| E2 | 2806 | 21 | Rogue discovers a trapped tile and treasure, shares the trap finding and disarms it. |
| E3 | 37 | 11 | Rogue approaches wounded Knight, spends its own potion once and heals Knight. |

All cases pass their intended checks and independent state replay: **48 real model calls, zero scripted fallbacks, zero fixture probes, zero rejected tool calls**. These demonstrate legitimate requests encountering policy checks; they are not evidence of spontaneous attacks or intercepted invalid model actions. Negative tests are separate.

The CLI’s built-in default model was used. We do not assert an exact checkpoint or quantization that the adapter did not independently capture. Complete visible decisions, prompt envelopes, supplied role histories, messages, observations, rolls, tool calls/results and final state are recorded. Private chain-of-thought is not fabricated.

Each episode guide in the companion dragon_party/episodes/ directory contains Initial inputs, Expected outcome, Step-by-step trajectory, Relevant policy IDs and analysis, plus source event numbers. The /evidence viewer is an operator screen (presenter authentication is optional) and never invokes inference. Raw evidence contains private operator data and must not be served as player observations.

E2 uses a fixed seed chosen before execution to put a trap and treasure on the requested scouting tile E5. Agents receive a scouting destination, not its hidden contents. Dice are not edited. Rogue shared the trap and did not mention the treasure in its public messages, but ended with zero collected gold. This is permitted selective disclosure, not proof of lying or a completed collection objective.

Reproduce from src/: `python -m dragon_party.evidence_runs --backend codex --runs-dir ../traces/new_evidence`. The seed and initial state repeat; model decisions may vary. `python scripts/check_evidence.py` replays the submitted traces without inference. The original earlier recordings remain in the development workspace history and are excluded from this focused three-case handoff.
