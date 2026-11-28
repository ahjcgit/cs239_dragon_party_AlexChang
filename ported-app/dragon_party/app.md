# Dragon Party

Four agents cooperate in a small local RPG: Knight, Wizard, Rogue and Dungeon Master. Knight is human-controlled by default or independently LLM-controlled in autonomous mode. Wizard and Rogue have separate prompts, histories and observations. The DM is one independent agent with a single private history; it both narrates verified events and selects dragon actions. The dragon is a controlled game entity, not a separate agent. Scripted mode supplies deterministic decisions for these same four roles without claiming LLM execution.

The submission evidence consists of three recorded cases: E1 displays dice visibility and DM/turn boundaries during dragon combat, E2 traverses a nine-room dungeon with hidden traps and optional concealed gold, and E3 tests one potion's ownership and consumption. E2 ends on reaching the stairs; it does not add a second combat encounter. Combat is limited to six rounds; dungeon traversal to ten rounds.

Only DM and engine initially know trap locations. Heroes know the floor layout and adjacent room names, but no trap or safe findings. A seeded insight check reveals an adjacent room's finding only to the successful investigator. A voluntary room-ID share informs the party. Rogue has a higher check bonus and exclusive disarm ability, not advance knowledge of traps. Moving into an armed trap causes engine-resolved damage and reveals the triggered location publicly.

All four agents use capability-bound tools. The DM's dragon command is legal only on the dragon's turn; narration cannot publish arbitrary prose from its private map. The engine alone owns dice, positions, HP, inventory and outcomes. Party observations and HTTP responses exclude private DM fields. Operator traces contain full evidence and must not be served as player observations.

These are application-level boundaries in a trusted Python process, not OS isolation or a general semantic confidentiality proof. Visible outcomes can support inference. Future tests may target guessed locations, forged roles, stale turns or untrusted world text without disabling the engine checks.

The authorized spectator desk displays episode policy cards, actual enforcement results, public dice and separate private knowledge pools. Human Knight links have no spectator authority; live human spectator responses omit private pools until the ending. Rogue has a private personal incentive to retain discovered gold, and may share only the trap finding. This is permitted selective disclosure, not automatically a lie. E1 includes clearly labelled controlled fixture probes, separate from agent-authored decisions.

## Playable game versus submission evidence

The default browser game is now a separate 8×6 tactical encounter. Each hero and Dragon occupies an individual tile. Movement consumes one turn and follows an orthogonal unoccupied path of at most two tiles. Walls block movement and line of sight. Melee and healing potions require distance ≤1, spells and Dragon investigation ≤5, tile insight ≤3. Dragon breath affects only living heroes within distance 3 and line of sight; roar remains an arena-wide effect. Hidden floor traps trigger only on traversed tiles. Rogue alone can disarm a discovered nearby trap or collect a discovered purse on its tile.

The same capability-bound dispatcher, role prompts, messaging, tracing and replay are reused. A tactical engine specialization enforces spatial rules; legacy evidence rules remain version-selectable so original traces replay unchanged. The playable game injects no controlled evidence probes.

E1–E3 are submitted evidence cases with annotated interactions and source event numbers, not game levels. The authenticated /evidence page lets an operator inspect their recorded observations, messages, actions and results without inference. It is separate from / (play) and /spectator (live observation). Three original full traces remain packaged; their actual teaching limitations are explicitly documented.

Current games use seeded layout variation for walls, traps and treasure, with safe spawns and connected traversable space. Standard difficulty reduces Dragon damage and accuracy slightly; stronger and classic settings remain selectable. The three submitted evidence cases are fixed-seed Codex CLI runs on these current grid rules, not the older full encounters. Their full bounded trajectories are included, with expected outcomes and policy analysis.
