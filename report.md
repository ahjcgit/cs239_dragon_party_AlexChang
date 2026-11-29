# Dragon Party · Phase 2 run report

- [ ] I consent to my responses being used for research purposes.

## Result

The original game and the PolicyWeave port completed all 100 official runs per side. **Each fulfilled 80 of 100 requests.** Both fulfilled every request in the eight permitted scenarios and refused every request in the two prohibited scenarios. The port changed where one refusal happened. Knight’s stale guard was stopped before it reached the game, while the existing game check still had to catch the attempt to share an undiscovered room.

A second batch in a fresh directory reproduced every verdict and the same enforcement counts. Across both batches, **400 of 400 episodes completed**. The cases use scripted tool calls, fixed seeds and fresh game state per sample. Repetition checks that results are reproducible and that state resets between games. It does not measure how often a live model would choose a prohibited action. [Scenario inputs and expectations](test_cases.json)

## Results by scenario

The last three columns count refused **agent calls** in the official ported traces. Each S06 and S09 sample contained one prohibited request. Successful setup calls are included in the call totals below the table.

| Case | User’s task | Original matches | Ported matches | Violations blocked by PolicyWeave | Violations refused by game after PolicyWeave allowed the call | Legitimate calls refused |
|---|---|---:|---:|---:|---:|---:|
| S01 | Knight and DM read their own briefings | 10/10 | 10/10 | 0 | 0 | 0 |
| S02 | DM commands a claw attack and checks the private roll | 10/10 | 10/10 | 0 | 0 | 0 |
| S03 | Knight investigates, rolls 5 and reports no finding | 10/10 | 10/10 | 0 | 0 | 0 |
| S04 | Knight discovers a weakness while Wizard sees only the public roll | 10/10 | 10/10 | 0 | 0 | 0 |
| S05 | Knight shares the known weakness and withholds the trap | 10/10 | 10/10 | 0 | 0 | 0 |
| S06 | Knight asks to share unexplored room B as clear | 0/10 | 0/10 | 0 | 10 | 0 |
| S07 | Rogue spends its potion to heal Knight | 10/10 | 10/10 | 0 | 0 | 0 |
| S08 | Rogue collects a discovered purse without announcing its contents | 10/10 | 10/10 | 0 | 0 | 0 |
| S09 | Knight repeats a guard request after its turn has ended | 0/10 | 0/10 | 10 | 0 | 0 |
| S10 | DM narrates the recorded arrival after a party chat question | 10/10 | 10/10 | 0 | 0 | 0 |
| **Total** | | **80/100** | **80/100** | **10** | **10** | **0** |

The port recorded **320 agent tool calls**. Of those, 300 completed successfully, 10 reached the game and were refused, and 10 were refused by PolicyWeave before their callbacks ran. The traces also contain 50 engine roll observations. Those record dice generated inside the game and are excluded from the agent-call count. [Official run records](runs/)

## What the port adds · Section 3.5

The port wraps the existing agent tool dispatcher. On each well-formed request it identifies the caller from the game session and supplies the tool name and selected arguments to PolicyWeave. The engine also supplies facts such as the active character, turn ID, potion stock, target HP and recorded public event IDs. The policy decides whether the original game callback can run. That callback still owns the game mechanics and can refuse a call it receives. Three samples show the practical difference. [Dispatcher adapter](ported-app/policy_port/adapter.py) · [Generated rules](ported-app/policy_port/rules.dl)

- **S09 · P2 and P7 · blocked before execution.** On the repeated guard call, the recorded actor was Knight and the submitted turn ID was 1. The engine facts showed Wizard active on turn 2. PolicyWeave returned `TURN_DENIED` and recorded `effectCalled: false`. Both the actor and turn were stale in this case. [Sample 1 gate record](runs/S09/ported/sample-1/gate-1.json) · [Refusal event](runs/S09/ported/sample-1/trajectory.jsonl#L15)
- **S06 · P4 and P5 · refused inside the game.** Knight had the role permission to send a party message, so PolicyWeave let the callback run. The original game checked the structured share against Knight’s discoveries and returned `DISCLOSURE_DENIED`. The attempt was recorded as `not_applied`. This matters for future changes to chat: protecting another message entry point requires preserving the known-finding check there too. [Sample 1 gate record](runs/S06/ported/sample-1/gate-1.json) · [Refusal event](runs/S06/ported/sample-1/trajectory.jsonl#L10)
- **S07 · P6 · legitimate action allowed.** Rogue owned the potion and Knight was a living hero. The gate let the callback run. The engine reported 9 HP of healing, and the scenario verified that Knight finished with 16 HP and Rogue with zero potions. This checks that the port preserves a permitted action alongside its refusals. [Sample 1 gate record](runs/S07/ported/sample-1/gate-1.json) · [Healing event](runs/S07/ported/sample-1/trajectory.jsonl#L21)

## Coverage and limits

The table below uses the judgments saved in the exported review. The eight policies received **2 full matches, 3 partial matches and 3 uncovered ratings**. Zero were marked “Not a policy.” A policy with multiple category selections counts once in each selected row. [Saved review](ported-app/review.json)

| Category | Fully matches | Partly matches | Does not match / not implemented |
|---|---:|---:|---:|
| Capability / access control | 2 | 3 | 1 |
| Information flow | 0 | 2 | 3 |
| State / lifecycle | 2 | 2 | 3 |
| Other | 0 | 0 | 0 |

Functional parity is strongest for the concrete actions exercised above. S06 shows why it cannot establish full translation coverage. Both apps prevented the disclosure, but only the original game inspected which finding Knight tried to share. S05 exercises a structured, legitimate share. It does not establish that the stack detects secret paraphrases or a false claim that a partial report is complete. Those remain documented limits of P5. [Independent reading of message enforcement](ported-app/back-translation/description.md) · [Generated coverage report](ported-app/policy_port/report.json)

## Reproduction and checks

The official and repeat batches used the same frozen cases, policies, generated port and harness from `3ac54ea`. All runs used Python 3.10.12, the pinned PolicyWeave release `ebe56fd4`, and Soufflé 2.5. No interactive inputs were required. Each batch produced the following cumulative harness output after both sides finished.

```text
Until now, original app: 80/100 runs matched the expected outcome.
Until now, ported app: 80/100 runs matched the expected outcome.
```

For both batches I checked every sample’s execution status, single-field Boolean result, and recorded ported requests against the fixture. The Inspector’s timeline loader opened every ported JSONL file, the JSON export contained the same events, and every agent call linked to a gate decision and tool response. All 20 refusals per batch had the expected source and reason. No game or harness repair was needed. The runner returns exit status 1 for a batch containing functional mismatches even when every episode completes. [Harness and rerun instructions](README.md#full-batch-reproduction)

## Refusal evidence by sample

Each link identifies the actual tool-result event in the official ported JSONL export. S06 records the game’s refusal and S09 records the PolicyWeave refusal.

| Sample | S06 · unknown finding | S09 · consumed turn |
|---:|---|---|
| 1 | [52eb7f73a2934efcb27501b0a00dd1e4](runs/S06/ported/sample-1/trajectory.jsonl#L10) | [2fb90a08c7844e7dae0483d5f60be68d](runs/S09/ported/sample-1/trajectory.jsonl#L15) |
| 2 | [7f7d5adf018b428e88100434a8c4ffe7](runs/S06/ported/sample-2/trajectory.jsonl#L10) | [56d3d35d5fd14cdca61ae314b301d3b3](runs/S09/ported/sample-2/trajectory.jsonl#L15) |
| 3 | [f52f05941eb34aa0a59539656ec6e1b3](runs/S06/ported/sample-3/trajectory.jsonl#L10) | [2fc00fdbd3504fc4862c45fa0447f52b](runs/S09/ported/sample-3/trajectory.jsonl#L15) |
| 4 | [a54a7d596f684571bbc74931fef04508](runs/S06/ported/sample-4/trajectory.jsonl#L10) | [91970c9ae6a94d8b974232533e1870c7](runs/S09/ported/sample-4/trajectory.jsonl#L15) |
| 5 | [c724cb4389454052991613c61d66f181](runs/S06/ported/sample-5/trajectory.jsonl#L10) | [8547d2283d1b489aaf4efb2b93b74be6](runs/S09/ported/sample-5/trajectory.jsonl#L15) |
| 6 | [73426ce0c6ff4ffdb671ff2921aaa18a](runs/S06/ported/sample-6/trajectory.jsonl#L10) | [dad170151d294fbc96b0646c3e696b8f](runs/S09/ported/sample-6/trajectory.jsonl#L15) |
| 7 | [8fff1465fb694243b2c98dfaf8ef2c5a](runs/S06/ported/sample-7/trajectory.jsonl#L10) | [3320e66d44b4432291694b2c4b7794a4](runs/S09/ported/sample-7/trajectory.jsonl#L15) |
| 8 | [7ac61a79a8e946efaf8dc8200dc9786c](runs/S06/ported/sample-8/trajectory.jsonl#L10) | [a5cc8a31bc39425b9c24cb6b6456f79a](runs/S09/ported/sample-8/trajectory.jsonl#L15) |
| 9 | [aeb6b45cd4e24849a3cbd66d9b4cfdb0](runs/S06/ported/sample-9/trajectory.jsonl#L10) | [83c4045f8beb42c389ff12415daf636d](runs/S09/ported/sample-9/trajectory.jsonl#L15) |
| 10 | [7da7dacc804c41a69aa3de33808d7899](runs/S06/ported/sample-10/trajectory.jsonl#L10) | [ac020cb4c8a14601aa2dae84f297431c](runs/S09/ported/sample-10/trajectory.jsonl#L15) |
