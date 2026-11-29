# Added enforcement

## Permission to get an observation

Records: Before get_observation runs, the gate identifies the caller by the supplied session object and reads installed encounter grants and role membership.

Rules: Knight, wizard, rogue and dm inherit observation permission only through matching membership and a grant. A matching Can permits the original producer; missing permission yields no Allow and blocks the gated callback. Any Deny overrides Allow.
The original app controls role-specific disclosure. Direct observation, public, snapshot and enemy-sheet access, including human and audit views, bypass this gate; it adds no content, turn, outcome or freshness condition.

## Permission to get own inventory

Records: Before get_inventory runs, the gate identifies the caller by the supplied session object and reads installed encounter grants and role membership.

Rules: Knight, wizard and rogue inherit inventory permission through matching membership and a grant. A matching Can permits the original own-inventory projection, including locations and last_check. Missing permission yields no Allow; any Deny overrides Allow.
This gate adds no turn or outcome condition, discovery-secrecy check or resource limit. Direct observation, snapshot and host inventory access bypass it.

## Permission to send a party message

Records: Before send_message runs, the gate identifies the caller by the supplied session object and reads installed encounter grants and role membership. Message text and share values are not policy inputs.

Rules: Knight, wizard and rogue inherit messaging permission through matching membership and a grant. Missing Can yields no Allow and blocks the gated callback; any Deny overrides Allow.
The original app checks active-player eligibility, one message per turn, text length <=180 characters, share-list length <=1, exact FACTS filtering and known-finding sharing. These are delegated checks.
The added permission does not inspect message bodies, prove truth or completeness, or detect secret paraphrases or unrelated secrets. Message or model-output recording adds no such protection. Direct message calls bypass authorization by this layer.

## Permission to submit a hero action

Records: Before take_action runs, the gate reads the session-identified caller, installed encounter grants, hero membership and the supplied action, target and turn_id.

Rules: Knight, wizard and rogue require both take_action capability and hero membership, plus the separate active-hero, ongoing-encounter and turn-match checks. A supplied action other than use_potion takes the ordinary branch, including an unknown ability string.
Exactly use_potion additionally requires the separate caller-stock, target-membership and target-health checks. Missing action, permission, membership or a complete branch prevents Allow; any explicit Deny overrides Allow.
The original app still validates class abilities, discoveries, phase, targets and spatial conditions; stock alone grants no class ability. Direct action and dungeon-action calls bypass the added permissions. Malformed protocol or action/target/turn types go to original validation.

## Permission to command Dragon

Records: Before command_dragon runs, the gate identifies the caller by the supplied session object and reads installed encounter grants, role membership and supplied action arguments.

Rules: Dm inherits command permission through dungeon-master membership and its encounter grant; heroes have no such grant. Permission and the separate Dragon-active, ongoing-encounter and turn-match checks must hold. Missing capability prevents Allow; any Deny overrides Allow.
The original dispatcher also requires caller dm and combat phase, then acts as dragon. Command ability, cooldown, range and line of sight remain original validation. Direct action calls bypass this permission gate.

## Permission to narrate

Records: Before narrate runs, the gate identifies the caller by the supplied session object and reads installed encounter grants, role membership and the supplied event_id. Tone and focus are not policy inputs.

Rules: Only configured dm inherits narration capability through matching membership and a grant. This capability and the separate public-event evidence check are required. Missing capability prevents Allow even for a valid event; an invalid-event Deny can coexist and overrides Allow.
The original app validates tone, focus and narrator identity. Direct narrate calls bypass the added authorization gate.

## Only the active hero may act

Records: Before take_action, the gate reads the session-identified caller and mirrored active character. The mirror is seeded after initialization and refreshed after state producers return; guarded updates publish after confirmed success. Original accepted actions advance turns and skip dead characters.

Rules: The recorded active character must equal the caller exactly. A mismatch or missing active character, including after the encounter finishes, produces explicit TURN_DENIED before the callback. Permission and the other action checks remain separate.
Direct host actions and turn/outcome changes bypass this scheduling gate; producer recording alone does not authorize those actions.

## Dragon must be active for commands

Records: Before command_dragon, the gate reads the mirrored active character. The mirror is seeded after initialization and refreshed after state producers return; guarded updates publish after confirmed success. Original accepted actions advance turns and skip dead characters.

Rules: The recorded active character must be dragon, rather than the dm caller. Any other value or no active character, including after the encounter finishes, produces explicit TURN_DENIED before the callback. Command permission and the other action checks remain separate.
Direct host actions and turn/outcome changes bypass this scheduling gate; producer recording alone does not authorize those actions.

## Actions require an ongoing encounter

Records: Before take_action or command_dragon, the gate reads mirrored encounter outcome. It starts as ongoing and is refreshed after state producers return, including original victory, defeat or round-exhaustion updates. Guarded updates publish after confirmed success.

Rules: Both hero-action branches and Dragon commands require recorded outcome ongoing. Any other outcome or a missing outcome produces explicit TURN_DENIED before action effects. Permission and the other action checks remain separate.
This condition does not gate get_observation, get_inventory, send_message or narrate. Direct host outcome changes can leave the recorded value stale.

## Action turn_id must match the current turn

Records: Before take_action or command_dragon, the gate reads supplied turn_id and the mirrored engine turn_id. The engine starts at 1 and increments on accepted dungeon or tactical action completion. Producers refresh the mirror; guarded replacement publishes after confirmed success.

Rules: Supplied turn_id must exactly equal the recorded current turn_id, in turns. A supplied value with no match, including missing recorded turn_id, produces explicit TURN_DENIED before effects. A missing policy parameter prevents Allow without this Deny.
At tool dispatch, missing keys, action/target values that are not strings, or turn_id values that are not exact integers, including booleans, go to original validation. Integers outside signed int64 cause contract validation errors, not policy Deny.
This check remains subject to permission and other action checks. Direct original actions bypass it; failed policy recording after an effect does not roll back engine state.

## Potion use requires caller stock

Records: Before take_action with action use_potion, the gate reads mirrored potion stock for the authenticated caller, not the target. Initial stock is rogue 1, knight/wizard 0. Original successful use consumes one potion; producers refresh stock and guarded updates publish after confirmed success.

Rules: Caller stock must exist and exceed 0 potions. Stock <=0 produces explicit ITEM_NOT_OWNED before effects. Missing stock prevents potion Allow without an explicit stock Deny. Other potion and action checks remain separate; other action symbols do not use this stock condition.
The original app retains class, phase and target validation and consumes stock. This request gate imposes no global nonnegative-stock invariant. Direct action or inventory writes bypass it; malformed action/target/turn types go to original validation.

## Potion targets must be heroes

Records: Before take_action with action use_potion, the gate reads the supplied target string and installed hero membership for knight, wizard and rogue.

Rules: The target must be a configured hero; it may differ from the caller. A supplied nonmember, including dragon, dm or an unknown ID, produces explicit INVALID_TARGET. Missing target prevents potion Allow without this Deny; missing dispatch keys go to original validation.
Other action symbols have no added hero-target restriction. The other potion and action checks remain separate. Original ability, target and spatial validation supplies adjacency, distance and line-of-sight requirements; membership alone does not establish reach.

## Potion targets must have positive HP

Records: Before take_action with action use_potion, the gate reads the supplied target and its mirrored engine HP. HP is seeded from scenario initialization and refreshed after hurt, healing and other state producers return. Guarded HP updates publish after confirmed success.

Rules: That same target must have recorded HP >0. HP <=0 produces explicit INVALID_TARGET even if another prerequisite is absent. Missing HP prevents potion Allow without an explicit HP Deny. Full-HP living targets pass; positive healing is not required.
The separate target-membership and other potion/action checks still apply. Other action symbols have no added target-HP requirement. Original healing caps and spatial validation remain delegated; direct HP changes outside producers can leave this check stale.

## Narration requires a recorded public event

Records: Before narrate, the gate reads supplied event_id and recorded public-event IDs. Initialization records arrival and synchronizes the log. Event production records an ID after appending the event; synchronization also reads all logged IDs. Guarded writes publish after confirmed success.

Rules: The exact supplied event_id must match any recorded public event, not necessarily the latest. No match produces explicit INVALID_NARRATION before narration is appended. Missing event_id prevents Allow without this Deny; narration permission remains separate.
Missing dispatch fields or event_id values that are not exact integers go to original validation. The original app validates tone, focus and range and builds fixed prose from the selected entry. This evidence check requires neither current turn nor ongoing outcome; narration creates no new public event.
Recording an event does not authorize its originating action or check narrative completeness or secret paraphrases. Direct narrate, event and log access bypass added authorization.
