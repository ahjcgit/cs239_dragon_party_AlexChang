# Current validation — 2026-10-29

90 offline tests pass. New tests cover seeded map reproducibility, layout diversity/connectivity, safe spawn tiles, hidden-map projections, fresh recorded game seeds, DM control in all evidence cases, and Standard difficulty between Classic and Challenging.

Three new Codex CLI evidence windows use tactical layout version 2 and Standard difficulty: E1 16 calls, E2 21, E3 11. All four roles participate in each. All intended interaction checks pass; zero scripted fallback, fixture probes or rejected tool calls. All three independently replay. These are complete bounded evidence windows, not complete games or malicious-action interceptions. Exact model checkpoint is not verified beyond CLI-default selection.

An initial sandbox-blocked attempt and an interrupted worker using outdated case initialization remain in development history; neither is submitted or counted as successful evidence. The selected index identifies only completed verified runs.

Previous real traces and helpdesk files are preserved. The old submission evidence copy has been moved intact to the trace archive. See EVIDENCE.md and the episode guides for actual inputs, trajectories, expected outcomes and policy analysis. See BALANCE.md for the 50-seed difficulty comparison.

Local presenter mode: 92 offline tests pass. Open operator routes require no presenter key, while human private-audit suppression and character-action session checks remain intact. Explicit keyed mode continues to reject unauthenticated operator requests.
