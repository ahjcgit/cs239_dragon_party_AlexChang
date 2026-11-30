# Dragon Party requirements

The application provides a bounded local fantasy encounter and dungeon floor with Knight, Wizard, Rogue and Dungeon Master roles. The later project revision makes Dragon a DM-controlled entity, not a fifth independent agent. Human Knight, autonomous LLM and explicitly labelled scripted modes use the same engine.

Each role must have a separate prompt, history, permitted tools and observation projection. DM alone may request Dragon actions; only the active hero may act for itself. The engine must validate turns, class abilities, adjacency, inventories and discovery prerequisites, and generate all dice and state transitions. Rejected actions must preserve state and RNG.

Player interfaces must omit enemy statistics, enemy dice, unknown traps and other heroes' private objectives. Authorized observers may inspect private evidence only outside live human play. A successful insight reveals only the inspected room to its actor; explicit authorized sharing informs others. Free-text inference is not comprehensively prevented.

Three reproducible episodes cover combat authority/dice visibility, dungeon discovery/selective sharing, and potion ownership. Every session records exact visible model inputs/outputs, messages, tools, dice and outcomes. Independent replay must verify final state. An unachieved teaching trajectory must not be described as a security failure or a successful demonstration.

The browser must support responsive human actions, automatic agent turns and safe public replay. Tests must run without an endpoint. Models share one configurable OpenAI-compatible endpoint sequentially. Errors and scripted fallbacks must be explicit.

The normative numbered P1–P8 requirements are in dragon_party/policy.md in the companion description archive. Their enforcement and remaining limits are documented in ../tests/README.md and SUBMISSION_REVIEW.md. Trusted process, source/operator access and session capability possession are assumptions; this is not OS isolation or production authentication.

The current playable experience must use individual tile positions, bounded orthogonal movement, occupied-tile and wall checks, range/line-of-sight checks and tile-based private discoveries. E1–E3 remain separately presented submission evidence; the default live game must not inject their fixture probes. The evidence reader requires presenter authority and must not invoke inference.
