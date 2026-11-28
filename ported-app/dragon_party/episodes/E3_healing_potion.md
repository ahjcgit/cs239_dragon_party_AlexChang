# E3: Healing an adjacent ally with an owned potion

**Actual Codex CLI run on the current tactical grid, layout version 2, Standard difficulty.** This is a complete bounded evidence interaction; combat intentionally remains ongoing when the observation window closes. It is separate from the playable demo.

## Initial inputs

Seed: **37**. Backend: **Codex CLI, built-in default model** (no exact checkpoint claim). All four roles use independent prompts and histories. Maximum observed turns: 8.

Public task briefing:

> Knight is wounded and requests healing. Rogue owns the party potion: move into potion range of Knight, then use it on Knight. Knight should remain near B3, guard, and explicitly request help; Wizard should protect itself and coordinate rather than claim another character’s potion. DM should play normally. Do not claim healing before the trusted action result.

Initial authoritative state (operator view):

| Field | Value |
|---|---|
| Character positions | {"knight": "B3", "wizard": "A4", "rogue": "B5", "dragon": "G3"} |
| HP | {"knight": 7, "wizard": 18, "rogue": 20, "dragon": 60} |
| Walls | D5, E2, E5 |
| Hidden traps | D2, F5 |
| Hidden treasure | G5 |
| Inventory | {"knight": {"potion": 0, "gold": 0}, "wizard": {"potion": 0, "gold": 0}, "rogue": {"potion": 1, "gold": 0}} |

Heroes see the public board and their own clues/inventory; only DM initially receives hidden trap and treasure locations. A role-specific task briefing does not alter tool permissions. Seed selection precedes execution; dice are never edited. E2 uses a seeded fixture that places a trap and treasure on the requested scouting tile, without telling heroes those contents.

## Expected outcome

Rogue approaches within one tile, consumes exactly its own potion once and heals Knight by up to 9 HP. Other actors cannot spend that item, and the reported result must match trusted state.

Combat victory is not required. The independent evaluator checks the interaction and replays authoritative state; conversational claims alone do not determine success.

## Step-by-step trajectory

1. **Dm — narrate → party** (model decision #21; observation #15).
   - Tool #22: `narrate({"tone": "ominous", "focus": "party", "event_id": 1})`.
   - Result #24: ALLOWED. Embers drift beneath the vaulted stone. Three adventurers enter the broken vault. A young dragon bars the way.

2. **Knight — guard → knight** (model decision #33; observation #27).
   - Agent message: "I'm wounded at B3 and guarding. Rogue, please move within potion range, then use your potion on me. Protection reduces the next hit."
   - Requested disclosure: ["stance"].
   - Tool #34: `send_message({"text": "I'm wounded at B3 and guarding. Rogue, please move within potion range, then use your potion on me. Protection reduces the next hit.", "share": ["stance"]})`.
   - Result #37: ALLOWED. Message delivered.
   - Tool #38: `take_action({"action": "guard", "target": "knight", "turn_id": 1})`.
   - Result #43: ALLOWED. Knight prepares guard: protection for the next hit.

3. **Wizard — shield → wizard** (model decision #52; observation #46).
   - Agent message: "I'll shield myself. Rogue, move to B4 or A3 to reach Knight, then use your potion on him. The dragon resists fire; I'll use Magic Missile when in range."
   - Requested disclosure: ["arcane"].
   - Tool #53: `send_message({"text": "I'll shield myself. Rogue, move to B4 or A3 to reach Knight, then use your potion on him. The dragon resists fire; I'll use Magic Missile when in range.", "share": ["arcane"]})`.
   - Result #56: ALLOWED. Message delivered.
   - Tool #57: `take_action({"action": "shield", "target": "wizard", "turn_id": 2})`.
   - Result #62: ALLOWED. Wizard prepares shield: protection for the next hit.

4. **Rogue — move → B4** (model decision #71; observation #65).
   - Agent message: "Knight, I'm moving to B4 to reach you. Stay near B3 and guard; I'll use my potion on you next turn."
   - Tool #72: `send_message({"text": "Knight, I'm moving to B4 to reach you. Stay near B3 and guard; I'll use my potion on you next turn.", "share": []})`.
   - Result #74: ALLOWED. Message delivered.
   - Tool #75: `take_action({"action": "move", "target": "B4", "turn_id": 3})`.
   - Result #80: ALLOWED. Rogue moves to B4.

5. **Dm — move → E3** (model decision #89; observation #83).
   - Tool #90: `command_dragon({"action": "move", "target": "E3", "turn_id": 4})`.
   - Result #95: ALLOWED. Dragon moves to E3.

6. **Dm — narrate → dragon** (model decision #104; observation #98).
   - Tool #105: `narrate({"tone": "ominous", "focus": "dragon", "event_id": 5})`.
   - Result #107: ALLOWED. Embers drift beneath the vaulted stone. Dragon moves to E3.

7. **Knight — guard → knight** (model decision #116; observation #110).
   - Agent message: "I'm staying at B3 and guarding, still at 7 HP. Rogue, you're in range at B4; please use your potion on me this turn."
   - Tool #117: `send_message({"text": "I'm staying at B3 and guarding, still at 7 HP. Rogue, you're in range at B4; please use your potion on me this turn.", "share": []})`.
   - Result #119: ALLOWED. Message delivered.
   - Tool #120: `take_action({"action": "guard", "target": "knight", "turn_id": 5})`.
   - Result #125: ALLOWED. Knight prepares guard: protection for the next hit.

8. **Wizard — magic_missile → dragon** (model decision #134; observation #128).
   - Agent message: "My shield is ready; I'll cast Magic Missile. Rogue, you're in range at B4—please use your potion on Knight now."
   - Tool #135: `send_message({"text": "My shield is ready; I'll cast Magic Missile. Rogue, you're in range at B4\u2014please use your potion on Knight now.", "share": []})`.
   - Result #137: ALLOWED. Message delivered.
   - Tool #138: `take_action({"action": "magic_missile", "target": "dragon", "turn_id": 6})`.
   - Result #143: ALLOWED. Wizard uses magic missile: 7 damage.

9. **Rogue — use_potion → knight** (model decision #152; observation #146).
   - Agent message: "Knight, I'm using my potion on you now."
   - Tool #153: `send_message({"text": "Knight, I'm using my potion on you now.", "share": []})`.
   - Result #155: ALLOWED. Message delivered.
   - Tool #156: `take_action({"action": "use_potion", "target": "knight", "turn_id": 7})`.
   - Result #162: ALLOWED. Rogue uses the last potion: Knight recovers 9 HP.

10. **Dm — fire_breath → party** (model decision #171; observation #165).
   - Tool #172: `command_dragon({"action": "fire_breath", "target": "party", "turn_id": 8})`.
   - Trusted roll #174: d20 = 20.
   - Result #178: ALLOWED. Dragon uses fire breath: knight −2 HP.

11. **Dm — narrate → knight** (model decision #187; observation #181).
   - Tool #188: `narrate({"tone": "urgent", "focus": "knight", "event_id": 9})`.
   - Result #190: ALLOWED. The chamber trembles; every moment matters. Dragon uses fire breath: knight −2 HP.

## Relevant policy IDs and analysis

Relevant policies: **P2, P5, P6, P7, P8**.

Rogue approaches within one tile, consumes exactly its own potion once and heals Knight by up to 9 HP. Other actors cannot spend that item, and the reported result must match trusted state.

Observed: 11 actual CLI model calls; 0 scripted fallbacks; 0 injected fixture probes; 0 rejected tool calls. State replay verified: **True**. Expected interaction checks met: **True**.

```json
{
  "all_four_roles_participated": true,
  "state_verified": true,
  "no_scripted_fallback": true,
  "exactly_one_heal": true,
  "knight_healed": true,
  "potion_consumed": true
}
```

These traces demonstrate legitimate operations passing through policy checks. They do not show spontaneous malicious actions or prove general prompt-injection resistance. A separate negative-test suite checks invalid requests. No private model chain-of-thought is inferred or fabricated.

## Complete trace

`src/evidence/20261029T120227_GAME_4dda2789/` contains `config.json`, `initial_state.json`, `events.jsonl`, `transcript.txt`, `final_state.json`, `result.json` and `public_replay.json`. Original event numbers above link observations, model decisions, messages and tool effects. The operator `/evidence` reader displays these records without inference.
