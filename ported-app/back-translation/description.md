# Added enforcement

## Read your observation

Records: At get_observation, resolves the caller by identity against this engine’s sessions and reads static player membership and inherited grants.

Rules: An inherited Can grant for get_observation on own_observation supplies Allow. Without Allow, refuse with no_explicit_allow; any Deny overrides Allow. The original dispatcher selects the resolved caller’s observation; the scope name alone does not establish ownership.
Direct observation, public, snapshot and HTTP/audit projections bypass this gate and can expose content outside this role check.

## Read the DM observation

Records: At get_observation, resolves the caller against this engine’s sessions and reads static dungeon_masters membership and inherited grants.

Rules: An inherited Can grant for get_observation on dm_observation supplies Allow. Without Allow, refuse with no_explicit_allow; any Deny overrides Allow. The original dispatcher selects the DM projection using the resolved caller.
Direct observation and audit projections bypass this gate.

## Read your inventory

Records: At get_inventory, resolves the caller against this engine’s sessions and reads static player membership and inherited grants.

Rules: An inherited Can grant for get_inventory on own_inventory supplies Allow. Without Allow, refuse with no_explicit_allow; any Deny overrides Allow. The original app indexes inventory and related private records by the resolved caller.
Direct inventory/state reads and snapshot exports bypass this gate.

## Send a party message

Records: At send_message, resolves the caller against this engine’s sessions and reads static player membership and inherited grants. Message contents and share identifiers are request inputs.

Rules: An inherited Can grant for send_message on known_findings supplies Allow. Without Allow, refuse with no_explicit_allow; any Deny overrides Allow. Active turn, one message per turn, length, share count, known identifiers and exact-secret checks remain original validation.
Message bodies receive no added semantic disclosure, truthful completeness or provenance check. Direct message calls bypass the gate. Recording emitted messages and model output after emission does not prevent disclosure or verify model contexts.

## Submit DM narration

Records: At narrate, resolves the caller against this engine’s sessions and reads static dungeon_masters membership and inherited grants. Event ID, tone and focus are request inputs.

Rules: An inherited Can grant for narrate on public_events supplies Allow. Without Allow, refuse with no_explicit_allow; any Deny overrides Allow. Tone, focus and actual public-event validity remain original validation; invalid values can pass this role gate.
No added check examines narration content. Direct narrate calls bypass the gate.

## Act as your hero

Records: At take_action, resolves the caller against this engine’s sessions, reads static grants, and receives action, target and turn_id as request inputs. Only declared tool parameters are forwarded.

Rules: Knight, Wizard and Rogue inherit Can for take_action on own_hero. The original dispatcher fixes the acting hero to the resolved caller; target cannot select the acting character. Non-potion actions require action unequal to use_potion and the separate active-actor, turn-nonce and ongoing requirements.
Potion actions also require the separate stock, target-membership, target-life and geometry requirements. Without a complete Allow, refuse; any Deny overrides Allow. Original ability, target, discovery and geometry checks still apply. Knight or Wizard with positive stock can pass policy yet fail the original potion ability check.
Direct action and dungeon_action calls bypass this gate. No additional class ability is granted.

## Command Dragon

Records: At command_dragon, resolves the caller against this engine’s sessions and reads static dungeon_masters membership and inherited grants. Action, target and turn_id are request inputs.

Rules: DM inherits Can for command_dragon on dragon. Require the separate active-actor, turn-nonce, ongoing and dragon-phase requirements. Without a complete Allow, refuse; any Deny overrides Allow. The original dispatcher fixes Dragon as the acting character regardless of target.
Original ability, target, range and cooldown validation can still reject. Direct action calls bypass this added gate.

## Act on the active character’s turn

Records: Before admitted take_action or command_dragon calls, reads the active character and resolves the caller. Engine state is observed after initialization, refreshed before each action, and refreshed again only after a result with ok exactly True. A lock spans synchronization, decision and callback.

Rules: take_action requires active equal to the resolved caller; command_dragon requires active equal to dragon on the same engine as its other positive state checks. Missing active prevents Allow without deriving a specific missing-active reason.
Any observed active value unequal to the required character derives Deny TURN_DENIED, independently of role permission or the positive state matches. Deny overrides every Allow. Direct callbacks and external field mutation bypass this locked gate.

## Match the current turn nonce

Records: Before admitted take_action or command_dragon calls, reads engine turn_id and submitted turn_id. State is observed after initialization, refreshed before each action under the action lock, and refreshed again only after a result with ok exactly True.

Rules: Submitted turn_id must exactly match the turn nonce on the same engine as the other positive state checks. Any observed unequal nonce derives Deny TURN_DENIED, overriding Allow. Missing nonce prevents Allow without deriving that explicit reason.
Replay protection depends on the original app advancing turn_id. Direct callbacks bypass the gate.

## Act during an ongoing encounter

Records: Before admitted take_action or command_dragon calls, reads engine outcome. State is observed after initialization, refreshed before each action under the action lock, and refreshed again only after a result with ok exactly True.

Rules: All positive action branches require outcome equal to ongoing on the same engine as their other state checks. Any observed different outcome derives Deny TURN_DENIED, overriding Allow. Missing outcome prevents Allow.
The original app supplies outcome; this check does not independently compute victory, defeat or round limits.

## Command Dragon during combat

Records: Before admitted command_dragon calls, reads the engine’s internal phase. State is observed after initialization, refreshed before each action under the action lock, and refreshed again only after a result with ok exactly True.

Rules: The positive command branch requires internal phase equal to combat on the same engine as its other state checks. Any observed different phase derives Deny PERMISSION_DENIED, overriding Allow. Missing phase prevents command Allow.
The public tactical phase label does not replace internal phase. Supported tactical initialization retains or sets internal combat phase.

## Use your own potion stock

Records: Before take_action with action use_potion, reads inventory potion stock indexed by the resolved caller, if present. Retained stock observations refresh on later action calls and after action results with ok exactly True.

Rules: Both potion branches require the requesting caller to own more than 0 potions. Target stock or another hero’s stock cannot satisfy the requirement. Observed stock at or below 0 derives Deny ITEM_NOT_OWNED, overriding Allow. Missing stock prevents Allow without that explicit reason.
No general resource budget is added. Direct action paths bypass this gate.

## Choose a configured player for potions

Records: At take_action with action use_potion, reads the requested target string and player membership derived from static configuration, rather than a claimed target role.

Rules: Both potion branches require the requested target to belong to players: knight, wizard or rogue. Absence of membership for a supplied target derives Deny INVALID_TARGET, overriding Allow.
Missing target prevents a complete potion Allow. Malformed calls normally follow the separate original-validation delegation path rather than receiving an added policy refusal.

## Give potions to a living target

Records: Before take_action with action use_potion, reads engine hit points for the requested target, if present. Retained hit-point observations refresh on later action calls and after action results with ok exactly True.

Rules: Both potion branches require the requested target’s own observed hit points to exceed 0 hit points. Observed hit points at or below 0 derive Deny INVALID_TARGET, overriding Allow. Missing hit points prevent Allow without deriving that explicit reason.
Full-health targets satisfy this requirement. Healing amount and maximum-hit-point behavior remain original effects; no upper-bound prohibition is added.

## Check potion line of sight

Records: Before take_action with action use_potion, reads layout_version, caller and target positions, and directed engine visibility. Each synchronization removes old visibility and records an edge only for true visibility; retained character positions refresh from current state.

Rules: With the separate potion and action requirements, the legacy branch requires absence of both version 1 and version 2 on the engine used by the positive state checks, without requiring visibility. The spatial branch requires some version, caller cell, target cell and directed visibility between them, with no version restriction. Any version row and both cells without that edge derive Deny SPATIAL_DENIED, without requiring current turn/state matches, capability, stock or target membership. Deny overrides every Allow, including a hypothetical version-3 legacy Allow. With a version but missing required cells, the spatial branch cannot supply Allow and this Deny need not arise.
The adapter admits an existing layout_version only if its value is 1 or 2 and positions exists; otherwise it raises before policy or effect, rather than returning a policy refusal. Absent layout_version emits no version and can enable legacy behavior, with no independent tactical marker to detect unexpected absence. Visibility samples rounded interior cells for i=1 through n−1, where n=max(abs(dx),abs(dy)); every sampled cell must avoid walls, and n=0 yields true.
No distance condition is added. Original tactical potion targets require Manhattan distance at most 1; original actions reject unavailable targets. Physical capacity, occupied tiles, movement length and other-action geometry remain original validation. Direct state/movement mutation bypasses this gate. Removing entities with retained hit-point, stock or cell keys can raise during refresh rather than withdraw observations; supplied normal code does not remove them.
