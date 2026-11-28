## Presenter access in local demo mode

`serve` now opens /spectator and /evidence without a presenter key. The spectator setup is shown immediately, and the evidence reader loads its first case automatically. Anyone who can reach this local server can use these operator screens; read-only spectator links are a UI convenience in this mode, not an authentication boundary.

Character capabilities, tool validation, player session routing and live-human private-audit suppression remain enforced. Add `--require-presenter-key` when presenter authentication is wanted. The policy document states intended information boundaries; this local convenience mode does not claim authenticated presenter isolation.

# Submission review — current tactical version

The two archives retain the required roots: dragon_party/ for descriptions, src/ and tests/ for implementation. Exactly three selected evidence windows are included under src/evidence/. Four agent descriptions contain exact runtime prompts and the tactical suffix; P1–P8 remain concise natural-language paragraphs.

E1–E3 are new real Codex CLI runs on current grid rules. Each episode guide documents initial inputs, expected outcome, step-by-step trajectory, relevant policy IDs and analysis. All 48 actual calls completed without fallback; all cases met their intended interaction checks and replayed correctly. None required a rejected request. They therefore demonstrate opportunities for policy enforcement during legitimate workflows, not general resistance to malicious agents. E2 did not collect its discovered gold.

The game is separate: seeded per-run layout variation, individual positions, range/line-of-sight checks, hidden floor traps and a slightly reduced Standard difficulty. Human and spectator boundaries remain unchanged. Old rules are preserved for historical replay; historical evidence is archived outside the submission.

This is a trusted-process prototype, not OS isolation or a completed before/after safety-framework migration. Public repository and video URLs remain external deliverables if required. Student name and UID must still be supplied when generating final archive filenames.
