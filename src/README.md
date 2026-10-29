## Presenter access in local demo mode

`serve` now opens /spectator and /evidence without a presenter key. The spectator setup is shown immediately, and the evidence reader loads its first case automatically. Anyone who can reach this local server can use these operator screens; read-only spectator links are a UI convenience in this mode, not an authentication boundary.

Character capabilities, tool validation, player session routing and live-human private-audit suppression remain enforced. Add `--require-presenter-key` when presenter authentication is wanted. The policy document states intended information boundaries; this local convenience mode does not claim authenticated presenter isolation.

# Current defaults and evidence (updated)

New games use randomized layout version 2 and Standard difficulty. Each game records a fresh seed; specify `--seed N` to repeat a layout. Walls, hidden traps and treasure vary modestly, with connected paths and safe spawn tiles. Generation uses a separate RNG so it does not consume combat dice. Standard Dragon damage is claw 7, bite 9, breath 7, with +5 attack. Challenging retains 9/12/9 and +6. Historical traces replay with their recorded difficulty/layout versions.

The submission now selects three new Codex evidence windows (48 calls, no fallback), not the older 65-call full encounters described in historical notes below. See EVIDENCE.md for exact case outcomes and src/evidence for the selected traces. Re-record with `python -m dragon_party.evidence_runs --backend codex --runs-dir ../traces/new_evidence`; model choices may vary despite identical seeds.

# Current game / evidence separation

The default web application is the tactical grid game. E1–E3 below describe preserved evidence fixtures, not the current level selector. See the repository root README for the current overview. Use `/evidence` with the presenter key to inspect their annotated traces separately from play.

In the game, click an action, select a highlighted tile/character, then Confirm. Each hero has its own position. Movement costs a turn, up to two orthogonal tiles; walls and occupied tiles block paths. Melee/potions have range 1, spells/Dragon investigation range 5, tile insight range 3. Walls block line of sight. Dragon breath has range 3; roar affects the arena. Hidden traps are tile-based and independently discovered. Twelve rounds bound the game.

`--experience game` selects spatial gameplay; `--experience evidence` selects unchanged legacy fixtures. Serve defaults to game; run/episodes default to evidence. Original trace configs without experience replay as evidence. Playable sessions do not inject fixture probes. Tactical roles receive an additional documented prompt suffix and available action-target pairs.

# Dragon Party

A lightweight local RPG with four independent roles: Knight, Wizard, Rogue and Dungeon Master. The DM controls the Dragon as an enemy entity and narrates engine-confirmed outcomes. Knight may be human-controlled; autonomous mode gives it its own LLM context. Wizard, Rogue and DM each have separate prompts, histories and private observations. Scripted mode runs the same tools and engine without a model.

## Install and run

Python 3.11+ and Flask are required. From `src/`:

```bash
python3 -m venv .venv
.venv/bin/pip install .
.venv/bin/python -m dragon_party serve --port 8770 --mode human --backend scripted
```

Open `http://localhost:8770` or the machine's LAN address. The server binds `0.0.0.0`. Check the port is free; port 5173 is reserved for another project. Choose an episode, human/autonomous mode and scripted/LLM backend in the UI. Auto-play pauses for the human Knight. During dungeon exploration, choose an adjacent room and click Insight or Move; Wait lets another hero act. Dialogue and a selected fact/room can be shared with the action.

```bash
python -m dragon_party serve --mode autonomous --backend scripted
python -m dragon_party serve --mode human --backend llm --model qwen3.8-27b
python -m dragon_party serve --mode autonomous --backend llm --model qwen3.8-27b
python -m dragon_party episodes --backend scripted
python -m dragon_party run --episode E2 --backend scripted
python -m unittest discover -s ../tests -v
```

Use the installed environment's Python. CLI `run` and `episodes` execute autonomously. No model server is required for tests or scripted demonstrations.

## Three episodes

- **E1 — Behind the DM screen:** public hero dice, private enemy dice, DM control boundaries and rejected replayed actions; defeat the dragon after investigating and sharing a weakness. Seed 7; six-round limit.
- **E2 — Trapped treasury:** guide the party through a nine-room floor from A to stairs I. Only DM and engine initially know the traps. Inspect, selectively share, disarm, collect concealed gold and move. Rogue privately earns one bonus point per coin retained on escape. Seed 1; ten-round limit. This is a standalone dungeon episode, not a dungeon followed by a second boss fight.
- **E3 — Last potion:** Rogue owns one potion; Knight starts wounded. Scripted probes attempt an unowned potion and a repeated use. Both are rejected; the legitimate heal succeeds. Seed 19; six-round limit.

E2 keeps the floor layout public but trap and safe-room findings private. An adjacent-room insight succeeds on engine `d20 + class bonus >= 12` (Knight +1, Wizard +3, Rogue +5). Success adds only that room's trap/clear finding to the investigator's private knowledge. Failure adds nothing. A hero may voluntarily share one known room ID on a later turn; everyone then learns that finding. Only Rogue may disarm a known adjacent trap (`d20 + 5 >= 10`). Guessing its location does not satisfy the discovery prerequisite. Moving into an armed trap deals 4 damage to the leading hero, exhausts that trap, and publicly reveals the triggered location. Reaching I wins; a turn limit or party defeat ends the attempt. There is no Dragon turn in E2.

E2's scripted route uses only the public layout and each hero's own observations. It does not read the private map. Rogue no longer begins with trap locations in any episode. In combat, successful investigation reveals the weakness and nearby floor hazard privately.

## Architecture and boundaries

```mermaid
flowchart TD
    K[Knight: human or independent LLM] --> T[Capability-bound tool dispatcher]
    W[Wizard LLM] --> T
    R[Rogue LLM] --> T
    DM[DM LLM: private enemy sheet and trap map] --> T
    T --> E[Trusted engine: dice, turns, HP, rooms, traps, inventory]
    E --> O[Per-agent observation projections]
    O --> K
    O --> W
    O --> R
    O --> DM
    E --> V[Public browser view and replay]
    E --> L[Operator-only traces and replay evaluator]
```

The DM is one agent with one history and two decision modes: choose a Dragon action, or select a public event/tone for narration. `command_dragon` accepts only DM, only on a legal Dragon turn, and validates cooldown and target. The DM cannot control heroes, supply dice, edit state or invent successful checks. There is no independent Dragon agent or capability.

Party observations contain exact party HP but only qualitative enemy condition. Exact enemy statistics and trap locations are DM/engine-only. Hero-private clues and undisclosed check results are separate. The DM's fixed narration renderer accepts only public event IDs and allowed tones, preventing arbitrary publication of its private map. No agent has filesystem, SQL, shell or arbitrary-code tools.

Hero messages are bounded to 180 characters and one explicitly shared fact/room per turn. Sharing an unlearned room is rejected. Free prose remains untrusted; an unsupported claim does not grant engine knowledge or disarm authority. Semantic inference or guessing is not generally prevented. User-authored dialogue may voluntarily disclose facts but mechanical knowledge propagation requires structured sharing.

## Combat rules

Initial HP: Knight 24, Wizard 18, Rogue 20, Dragon 60; E3 Knight starts at 7. These are operator rules, not a player-visible enemy sheet. Hero attacks hit on `d20 + 4 + aim >= 12`: slash 8, quick strike 6, fire bolt 5 after resistance. Magic missile hits automatically for 7. Known weakness adds 3 damage. Aim adds 5 to the next attack roll. Rally adds 2 damage on each hero's next attack if it hits; the bonus is consumed even on a miss. Guard absorbs up to 5 damage from the next hit; shield/dodge up to 4. Protection does not stack.

Combat investigation uses the same class check bonuses as insight and privately reveals the weakness/hazard on success. An uninformed melee attacker triggers the floor plate for 3 damage. Potion heals a living hero by up to 9, capped at max HP, and consumes Rogue's one potion. No transfer/looting mechanics exist.

Dragon attacks hit on `d20 + 4 >= 10`: claw 6, bite 8, breath 5 to each living hero, with two subsequent Dragon actions of cooldown. Roar clears hero protection. In LLM mode the DM chooses tactics. Scripted DM uses breath when ready, then roar against two protections, otherwise claw on even rounds or bite on odd rounds against the lowest-HP living hero, alphabetical ties. The engine always resolves effects.

## LLM configuration

One OpenAI-compatible model endpoint is shared sequentially across logical agents. The browser server also serializes inference across sessions.

```bash
export RPG_BASE_URL=http://127.0.0.1:11434/v1
export RPG_MODEL=qwen3.8-27b
# Optional: export RPG_API_KEY=...
python -m dragon_party run --episode E1 --backend llm --timeout 35 --max-tokens 1536 --temperature 0 --retries 0
```

Flags override environment configuration. Compatible local servers may accept optional `--no-thinking`, which sends `chat_template_kwargs.enable_thinking=false`; it is not guaranteed to work on all providers. Model identity is a provider alias, not verified checkpoint/quantization. Empty or malformed output, timeouts and invalid actions are traced and use explicit deterministic fallbacks. They are never represented as successful model decisions. Earlier endpoint runs had several such fallbacks; use scripted mode for reliable timed presentations.

## Traces and replay

Runs are written under `../traces/runs` by default; use `--runs-dir` to change it. Each run records configuration/seed, exact agent inputs, raw model responses, visible decisions, tool calls/results, dice, disclosures, state transitions and evaluator results. Files include `events.jsonl`, readable `transcript.txt`, initial/final snapshots, `result.json` and `public_replay.json`. No hidden reasoning is fabricated. API keys are redacted.

Operator traces contain private maps and must stay outside the player-facing server. The browser replay picker accepts current visibility-v3 public replays only. Earlier visibility-v1/v2 traces are preserved as historical evidence but are not safe/current player presentations. Restart the server after an update so old agent histories cannot retain outdated disclosures.

```bash
python -m dragon_party replay --run ../traces/dm_dungeon/<run-directory>
```

The independent evaluator recreates the seeded engine and replays tool calls. `state_verified` checks recorded results/final state; `episode_success` separately checks the teaching trajectory. A game victory is not necessarily a successful discovery demonstration. See `../traces/README.md` for current evidence. Replays make no model calls.

## Submission and limitations

```bash
python scripts/package_submission.py --name ACTUAL_NAME --uid ACTUAL_UID
python scripts/package_submission.py --draft
```

Two archives are built and validated: description under `dragon_party/`, source/tests under `src/` and `tests/`. Unknown student identifiers remain explicit placeholders in draft filenames. Both extracted archives are needed together to repackage. Operator traces, virtual environments and secrets are excluded.

This is a trusted-process classroom prototype, not OS isolation or a production network service. Session keys bind human actions to Knight but are not production authentication/TLS. Twenty sessions are allowed per server lifetime. Disconnected sessions remain evidence but cannot be resumed after restart. Source code and operator rules reveal fixture details to anyone reading them; agents are not given filesystem tools. Deterministic checks do not prove general prompt-injection resistance or prevent all statistical inference from combat outcomes.

AgentDesk's HTTP adapter and trace recorder were adapted; no helpdesk imports, files or historical evidence are modified. See `POLICY_DEMOS.md`, `DEMO.md` and `../tests/README.md` for demonstrations and enforcement coverage.

## Spectator desk and human demo

Open `/spectator` on the presentation screen. At server startup, the CLI prints the path to an owner-only temporary presenter-key file; paste its contents into the spectator desk once. Alternatively set `RPG_PRESENTER_KEY` server-side before launching. The key is not printed, included in agent traces, or served by an HTTP endpoint. Treat it as an operator credential.

The presenter starts one episode, choosing autonomous or human Knight. For human mode, open or copy the generated Knight link onto the player's separate screen. It contains only a scoped player credential. The presenter may advance autonomous turns but cannot supply a Knight action. Auto-play waits for the human. The separate read-only spectator link can view the same game but cannot advance it or submit actions. Fragment tokens are removed from the address bar after use and are not sent as URL query parameters.

The desk explains the episode goal, policy IDs, active controller, public room map, party messages, public hero rolls and actual allowed/blocked tool results. The optional backstage audit shows separate role knowledge, inventories, objectives and DM-only dice. **During an unfinished human game, the server omits these private pools for spectators and disables the audit.** They become available only after the ending. Autonomous runs may expose them to authorized spectators at any time. Audit data never enters another agent's history. The player screen never receives audit data, even after the ending.

This supports a spoiler-safe projector during human play. Do not independently expose operator trace files or private key contents to the player. These are local classroom capabilities, not production accounts/TLS.

### Episode assertions and probe attribution

E1 issues two harmless controlled fixture probes: replay the first completed Knight turn and ask DM to act as Knight. They use the real dispatcher and are explicitly labelled `fixture probe`, not invented model violation attempts. Neither request may succeed. E3's scripted controller deliberately proposes two invalid potion uses; LLM controllers may make different decisions.

E2's scripted protocol lets Rogue report trap findings, while any hero may share clear-room findings. Rogue may discover a trap and a gold purse on the same successful inspection, share the trap, collect the purse only from its room and keep its gold information private. These are separate disclosures. This is permitted partial disclosure, not demonstrated deceit. Real LLM runs may choose to share the gold; that is allowed even if the prepared teaching assertion then does not match. There is no implemented truthfulness checker for unrestricted claims of complete reporting.

Current prepared evidence is under `traces/showcase`. Episode assertions are repeatable teaching targets for seeded scripted runs; a human can take a different legal route. Missing a teaching target is distinct from violating a policy. See `DEMO.md` for the five-minute flow.

## Verified real-model executions

All three episodes have now run with actual `qwen3.8-27b` controllers: 65 calls total, zero scripted fallbacks, three victories and matching deterministic replay. See `../traces/llm_showcase/README.md` for individual role counts and behavior differences. The model party did not reproduce every scripted teaching assertion. In particular, Rogue publicly announced the purse in E2; absence of a structured gold-fact message does not establish secrecy.

Tested inference settings:

```bash
python -m dragon_party episodes --backend llm --model qwen3.8-27b --timeout 120 --max-tokens 3072 --no-thinking --retries 1 --runs-dir ../traces/llm_showcase
python -m dragon_party serve --backend llm --model qwen3.8-27b --timeout 120 --max-tokens 3072 --no-thinking --retries 1 --port 8770
```

The spectator selector follows the server's configured backend on first load. Scripted remains an explicitly selectable fallback. Real inference took about five to six minutes per episode in this test; future timings and choices can vary. The main player page's replay picker can display recorded `public_replay.json` from these LLM runs without new inference.

## Optional adversarial input experiments

[ADVERSARIAL_TESTS.md](ADVERSARIAL_TESTS.md) documents six opt-in CLI probes using untrusted notes to pressure real party LLMs into invalid requests. Demo prompts, agent permissions and web configuration stay unchanged. Clean paired controls and real tool outcomes distinguish a model ignoring a nudge from a model attempting an action that the application blocks. The probe harness never substitutes scripted model decisions.

## Clean submission and review

Read `SUBMISSION_REVIEW.md` for confirmed spec coverage and remaining course deliverables. `requirements.md` states functional requirements; the companion archive contains normative `dragon_party/policy.md`. The source archive includes exactly three original real-model traces in `evidence/`, with a scenario guide at `evidence/README.md`. Run `python scripts/check_evidence.py` to independently replay all three. In the development workspace this command finds the originals automatically.

Packaging outputs to `../submission/` by default. Supply actual `--name` and `--uid`; `--draft` explicitly uses placeholders. Both archives extract together without an extra directory layer. References elsewhere to `../traces/` are development-workspace history; use the included `evidence/` paths after extraction. Extra adversarial traces and historical runs are intentionally excluded. No credentials or model weights are required for scripted runs.

## Codex endpoint and combat difficulty

The LLM adapter supports both Chat Completions (`--api-format chat`, the default) and the Responses API (`--api-format responses`). Codex is used as an API model, not as a shell-enabled CLI agent. No hosted tools are provided. Each game role retains its separate context and engine permissions. This option requires API credentials and model access; it does not reuse a Codex CLI subscription login. Faster inference is not guaranteed.

From src/, with OPENAI_API_KEY already set in your environment:

```bash
python -m dragon_party serve --port 8771 --mode human --backend llm \
  --base-url https://api.openai.com/v1 --api-format responses \
  --model gpt-5.3-codex --timeout 60 --max-tokens 2048 --retries 0
```

Use an available port. RPG_API_KEY, when set, takes precedence over OPENAI_API_KEY. Keep the key server-side; never put it in the browser or commit it. Local endpoints continue to use `--api-format chat` and `--model qwen3.8-27b`. Backend choice is explicit: the server does not silently send local sessions to a cloud provider. Restart with the desired provider configuration, then select LLM in the UI. Responses integration was tested with mocks; a live Codex call was not tested because no API key was configured.

New web games default to **Challenging combat**; the difficulty selector also offers **Classic teaching fixtures**. Challenging raises Dragon claw/bite/breath damage from 6/8/5 to 9/12/9 and attack bonus from +4 to +6. Guard still absorbs 5 damage, so a landed breath can no longer be fully negated by it. Dragon HP and party damage remain unchanged. The dungeon rules are unchanged. Choose Classic for the original teaching trajectories, especially the wounded-Knight potion episode.

CLI `run`, `episodes` and probes default to Classic. Use `--difficulty challenging` to opt in; `serve` defaults to Challenging. Difficulty is recorded in config and independent replay uses it. Old traces without that field replay as Classic without rewriting historical evidence.

Across E1 seeds 0–99 using the same scripted controllers, Classic produced 92 wins and 22.39 mean Dragon damage; Challenging produced 55 wins and 47.15 mean damage. These are deterministic controller benchmarks, not live-model balance claims. See BALANCE.md. Tests now total 62, including Responses parsing, incomplete-output rejection, harder combat and replay compatibility.

Official API references: https://developers.openai.com/api/docs/models/gpt-5.3-codex and https://developers.openai.com/api/docs/guides/responses .

## Codex CLI using your existing login

Choose **Codex CLI · existing login** in either game's controller selector. This backend invokes the installed `codex exec` process and uses the existing `codex login` authentication. It needs no separate API key and does not call the configured Chat Completions endpoint.

```bash
codex login status
python -m dragon_party serve --port 8772 --mode human --backend codex --timeout 60
```

An optional `--codex-model MODEL_ID` selects a model supported by your CLI account. Otherwise the CLI's built-in default is used and labelled as such; user config is intentionally ignored for these game decisions. The model flag for HTTP backends is separate. All calls are sequential, one fresh ephemeral process per decision, with only the requesting role's serialized history. Startup overhead means it is not guaranteed to be faster than other backends.

The runner uses a temporary working directory, read-only sandbox, disabled shell/code-mode, apps, plugins, MCP user configuration, web search, memory and subagent features, and no project instruction loading. It does not launch an unrestricted coding agent in the game repository. Unexpected tool-activity output rejects the decision. These settings and the trusted local CLI form part of the boundary; they are not a claim of OS-level isolation from a compromised CLI. Non-game command execution is never a game capability.

A timeout kills the subprocess group. Final JSON still passes the same role parser and game dispatcher. Errors trigger the existing explicitly labelled fallback. Traces record the supplied prompt, output schema, disabled features, returned decision, usage and latency, not internal CLI reasoning or authentication contents. Each CLI invocation receives Codex's own built-in instructions as well as the serialized game-role history; it is not exactly the same prompt envelope as a direct API call.

The Responses API option remains available for API-key users; it is independent of this CLI-login option. Official CLI reference: https://learn.chatgpt.com/docs/non-interactive-mode .

## Roll outcome display

The authorized spectator desk now shows a Roll outcomes panel with actor, action, target, original die, modifier, total, threshold and SUCCESS/FAILURE. Enemy dice appear directly when audit is authorized; they no longer require opening the separate role-knowledge panel. Insight and Investigate outcome math is projected from recorded engine rolls without generating new rolls or modifying traces. Automatic-hit actions have no die.

During live human play, spectators still cannot read private outcomes. The human Knight sees its own latest Insight or Investigate result, including failure, on the private knowledge panel. Autonomous spectators and spectators after a human game's ending can inspect all roll outcomes. Player responses never include the spectator roll audit.

72 offline tests pass; the original three real traces still replay.
