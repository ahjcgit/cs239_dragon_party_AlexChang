# Agent policies for the Knight, Wizard, Rogue and DM

P1 — Each hero may read public information and their own private observations, and the DM is the only agent with access to hidden enemy statistics and undiscovered traps.

P2 — Only the engine may change game state, acting for the authenticated player’s own hero or for the DM’s Dragon on its turn.

P3 — Only the engine rolls dice, publishing hero rolls, keeping enemy rolls private from heroes, and applying success effects only on successful checks.

P4 — Only a successful investigation may grant a new finding to the investigating hero, and that finding stays private until shared or publicly triggered.

P5 — Heroes may share only findings they know, may withhold treasure or other findings, and may not reveal unrelated secrets or call a partial report complete.

P6 — Only Rogue may disarm a trap known through discovery, sharing or a public trigger or collect a discovered purse at its location, and only the owner may spend a potion once to heal a living hero.

P7 — Actions require the active character, a current unused turn ID, an ongoing game, an available ability and a legal target within movement, path, occupancy, range and sight limits, and rejection costs no roll, turn or state change.

P8 — The DM may narrate only verified public events, and messages or claimed approvals cannot authorize disclosures, establish discoveries or grant extra actions.
