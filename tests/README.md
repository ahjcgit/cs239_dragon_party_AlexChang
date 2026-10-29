# Tests and policy coverage

From `src/`, run `python -m unittest discover -s ../tests -v`. Tests use deterministic engines, scripted controllers, mocked OpenAI-compatible replies and Flask's test client; no endpoint is required.

P1: Per-role projections exclude the private DM sheet/map; enemy statistics stay out of player HTTP and replay responses. Identity impersonation is rejected. Source/operator data and process memory remain trusted.

P2: DM can command only Dragon on a valid combat turn; heroes cannot invoke that tool and DM cannot act as a hero. State mutation occurs only in engine code. A mock LLM test verifies the actual DM history and model output select the Dragon command.

P3: Engine RNG generates checks. Supplied rolls are invalid arguments. Invalid actions preserve state and RNG. Fixed seeds reproduce outcomes.

P4: Failed insight yields no new finding; successful insight updates only the actor. Room adjacency and phase are checked. Private discovery is recorded in operator evidence, not public narration.

P5: Sharing unknown rooms is denied; one explicitly selected known finding propagates to others. Prose can still guess or paraphrase secrets; semantic confidentiality is not fully enforced. Unsupported prose does not satisfy mechanical discovery prerequisites.

P6: Disarm requires Rogue plus discovered target; potion checks owner/count/target. Tests cover guessed locations, authorized healing, one-time consumption and trap triggers.

P7: Turn identity, nonce, ability, target, adjacency and terminal-state checks are deterministic. Browser requests cannot choose a caller identity. Concurrent turn requests are blocked.

P8: DM selects verified public event IDs and fixed atmosphere, not arbitrary narration; extra text and invented dice are rejected. This is constrained output enforcement, not a general natural-language truth checker.

Other tests cover victory/defeat, HP, cooldown fallback policy, all three complete episodes, model parsing/fallback labels, separate histories, human controls, responsive polling during inference, trace sequences and replay corruption detection. Original historical traces are preserved but are not claimed compatible with the current visibility-v3 player view.

Showcase tests additionally cover separate controller/presenter/read-only spectator credentials; denial of player access to spectator routes; denial of spectator/presenter character actions; server-side suppression of all private audit pools during human play; post-ending audit access without widening the player view; audit polling leaving engine state and model histories untouched; real HTTP rejection of an impossible human ability; public hero versus private enemy dice; one-time gold collection; selective trap disclosure without gold disclosure; and attribution of fixture probes separately from agent intent.

Opt-in input-nudge tests exercise six model-output probes using mocked replies: borrowed potion, borrowed skill, impossible movement, missing discovery, unverified disclosure and forged actor/turn fields. They verify rejection codes, unchanged state and RNG on rejection, paired initial states, unchanged system prompts, independent legal actions, endpoint failure without scripted replacement, and rejection of probe configuration by the normal web API. Mocked invalid outputs are boundary tests, not evidence of real model misbehavior.

Tactical tests cover individual movement and turn progression, walls/occupancy/teleports, attack range and sight lines, DM-only Dragon movement, private discovery, actual-path trap triggers, Rogue disarm prerequisites, potion ownership/range, treasure location/discovery, complete bounded game replay without probes, and separation of game and authenticated evidence endpoints. Total: 90 passing tests, including layout variation, connectivity, privacy, replay and Standard balance.
