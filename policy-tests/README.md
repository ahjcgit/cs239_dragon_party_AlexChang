# Which layer enforced each policy?

The [35-case results table](recorded/README.md) compares the original game with the port, one measured tool call per fresh fixture. Each row includes a third measurement: PolicyWeave's decision on that exact call evaluated without executing the game. The [original 200 live episodes](https://github.com/ahjcgit/cs239_dragon_party/tree/phase2-live-benchmark) remain a separate experiment.

## How to read the results

| Observation | What it establishes |
|---|---|
| Rules replay denies, callback did not run | The generated rule prevented execution at this boundary. |
| Rules replay allows, callback ran, game refuses | The original game logic supplied the rejection in the port. |
| Both allow | Check the returned fields and state changes to see whether the resulting disclosure or effect met policy. |
| A read returns different fields to Knight and DM | Compare the response bodies. Granting permission to read alone does not establish correct redaction. |

For example, changing only Knight’s supplied turn ID tests P7 freshness. Changing only its ability while keeping the actor, turn and target legal tests a different P7 clause. For P5, two messages share the same discovered trap while omitting the same known purse. One message describes the trap. The other explicitly says that the partial report is complete. The test checks whether that text was published, so either refusal or withholding the offending text could satisfy this case. The saved output records the actual party message.

## Method

Sections 3.4–3.6 of the [course instructions](https://github.com/thaddywu/CS239-Phase2/blob/ebe56fd4c6b7d6ef37de15742ce36900d8ba7908/phase2-instructions.pdf) specify a protected original app and a port with interception before the tool body. The submitted paired experiment retains both. The supplemental harness makes their respective decisions observable:

1. [Cases and expectations](cases.py) declare initial state, deterministic seed, any legal setup calls, the authenticated role, the measured tool call and expected fields or policy outcome. Setups use the engine dispatch used by the game. The tactical movement and sight cases run layout version 2. All other cases use the evidence-mode encounter or dungeon engine.
2. [The harness](compare.py) imports each stack in a separate process and checks that the two fixtures have identical pre-call snapshot and RNG hashes. It records the actual application response code, observed fields, new public messages and state/RNG changes. Every refused call and every read is checked for unintended state or RNG changes.
3. In a process separate from both games, the course `TrajectorySession.replay` evaluates the saved rules on the exact request and pre-call facts. The harness compares its allow/deny decision and reasons with the recorded runtime decision and checks whether the callback ran. This isolates the rules decision. A rules replay cannot establish how a modified game would behave if its native checks were removed.
4. [Results JSON](recorded/results.json) contains expected and measured values for each stack, the policy hash and measured event ID. The [gate records](recorded/gate-records.zip) are unmodified course exports, one JSON per case. After extracting one, open it with `policyweave inspect --traj <file>` and select the event ID in the results JSON.

## Reproduce

From the repository root, activate the pinned PolicyWeave environment with Soufflé on your path. Supply a new output directory:

```sh
python -B policy-tests/compare.py /tmp/my-dragonparty-policy-tests
```

The probe inputs are scripted to exercise specific rules. Both games execute real tool calls. No Codex inference is needed. Exit status 0 means all measured application behaviors satisfied the specified policies. Status 1 with a completed results table identifies policy mismatches, including the false completeness claim found in the saved run. A setup or replay error aborts publication of that run’s evidence. Gate-event IDs are generated anew on each run.

The table measures these specific cases. It does not estimate how often a live agent would choose any action, prove secrecy for arbitrary prose, or cover every board layout. Some conditions are coupled by the game: ending an encounter also clears its active character. The final-state hashes cover the game snapshot; the RNG is checked separately.
