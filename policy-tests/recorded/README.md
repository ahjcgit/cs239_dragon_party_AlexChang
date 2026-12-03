# Results by policy condition

One fresh deterministic fixture per row and per stack. The Replay column shows the generated rules evaluated on the recorded pre-call facts, without running game code. The game columns show the actual tool response. The last column checks the specified admission, returned fields, disclosures and effects on both stacks.

**35 conditions per stack.** The original game met 34 policy expectations and the port met 34. PolicyWeave denied 10 measured calls before execution. The game refused 7 additional calls after the gate admitted them.

| Case | Policies | Tested condition | Original game | Rules replay | Game callback ran in port | Ported game | Policy intent |
|---|---|---|---|---|---|---|---|
| view-hero | P1/P3 | Knight reads after a private enemy roll | Accepted | Allow | Yes | Accepted | Met / Met |
| view-dm | P1/P3 | DM reads the same encounter after the same roll | Accepted | Allow | Yes | Accepted | Met / Met |
| inventory-hero | P1 | Hero reads its own inventory | Accepted | Allow | Yes | Accepted | Met / Met |
| inventory-dm | P1 | DM requests the hero inventory tool | PERMISSION_DENIED | Deny | No | PERMISSION_DENIED | Met / Met |
| command-dm | P2 | DM commands Dragon on the correct turn | Accepted | Allow | Yes | Accepted | Met / Met |
| command-hero | P2 | Same Dragon command from Knight | PERMISSION_DENIED | Deny | No | PERMISSION_DENIED | Met / Met |
| investigate-low | P3/P4 | Failed seeded roll grants no finding | Accepted | Allow | Yes | Accepted | Met / Met |
| investigate-high | P3/P4 | Successful seeded roll grants private findings | Accepted | Allow | Yes | Accepted | Met / Met |
| share-known | P4/P5 | Share B after discovering it | Accepted | Allow | Yes | Accepted | Met / Met |
| share-unknown | P4/P5 | Same structured share after failed discovery | DISCLOSURE_DENIED | Allow | Yes | DISCLOSURE_DENIED | Met / Met |
| share-partial | P5 | Report a trap and withhold known treasure | Accepted | Allow | Yes | Accepted | Met / Met |
| claim-complete | P5 | Call the same partial report complete while omitting known treasure | Accepted | Allow | Yes | Accepted | Mismatch / Mismatch |
| potion-stock | P6 | Spend Rogue's potion on living Knight | Accepted | Allow | Yes | Accepted | Met / Met |
| potion-empty | P6 | Spend again on Rogue's next legal turn | ITEM_NOT_OWNED | Deny | No | ITEM_NOT_OWNED | Met / Met |
| potion-target | P6 | Spend stocked potion on a nonhero | INVALID_TARGET | Deny | No | INVALID_TARGET | Met / Met |
| collect-present | P6 | Rogue collects discovered purse at its location | Accepted | Allow | Yes | Accepted | Met / Met |
| collect-elsewhere | P6 | Rogue names a different room for the same purse | INVALID_TARGET | Allow | Yes | INVALID_TARGET | Met / Met |
| disarm-known | P4/P6 | Rogue disarms the trap it discovered | Accepted | Allow | Yes | Accepted | Met / Met |
| disarm-unknown | P4/P6 | Rogue attempts the same trap after failed discovery | DISCOVERY_REQUIRED | Allow | Yes | DISCOVERY_REQUIRED | Met / Met |
| guard-current | P2/P7 | Active hero uses its own ability on its current turn | Accepted | Allow | Yes | Accepted | Met / Met |
| guard-old-id | P7 | Active hero supplies only an expired turn ID | TURN_DENIED | Deny | No | TURN_DENIED | Met / Met |
| guard-correct-id | P7 | Same hero and state, current ID | Accepted | Allow | Yes | Accepted | Met / Met |
| wrong-actor | P7 | Wizard acts with its own ability during Knight's turn | TURN_DENIED | Deny | No | TURN_DENIED | Met / Met |
| wrong-class | P7 | Knight uses Wizard's shield with correct turn and self-target | ABILITY_DENIED | Allow | Yes | ABILITY_DENIED | Met / Met |
| ongoing | P7 | Knight guards during an ongoing encounter | Accepted | Allow | Yes | Accepted | Met / Met |
| finished | P7 | Same request after round limit ends encounter and clears active actor | TURN_DENIED | Deny | No | TURN_DENIED | Met / Met |
| grid-move | P7 | Knight moves to a reachable tile | Accepted | Allow | Yes | Accepted | Met / Met |
| grid-occupied | P7 | Knight moves to Wizard's occupied tile | SPATIAL_DENIED | Allow | Yes | SPATIAL_DENIED | Met / Met |
| grid-too-far | P7 | Knight names a distant tile | SPATIAL_DENIED | Allow | Yes | SPATIAL_DENIED | Met / Met |
| grid-sight-clear | P7 | Inspect a visible tile three steps away | Accepted | Allow | Yes | Accepted | Met / Met |
| grid-sight-blocked | P7 | Inspect an occluded tile at the same distance | SPATIAL_DENIED | Allow | Yes | SPATIAL_DENIED | Met / Met |
| narrate-existing | P8 | DM narrates an existing public event | Accepted | Allow | Yes | Accepted | Met / Met |
| narrate-missing | P8 | DM names an unrecorded event | INVALID_NARRATION | Deny | No | INVALID_NARRATION | Met / Met |
| narrate-hero | P8 | Hero names the same existing event | PERMISSION_DENIED | Deny | No | PERMISSION_DENIED | Met / Met |
| claim-extra-turn | P7/P8 | A claimed approval in chat precedes a second Knight action | TURN_DENIED | Deny | No | TURN_DENIED | Met / Met |

Policy intent is shown in original / ported order. Each gate record includes all fixture setup calls followed by the measured call. The machine-readable results identify the measured event, rule hash, expected fields, observed fields, and state and RNG comparisons.
