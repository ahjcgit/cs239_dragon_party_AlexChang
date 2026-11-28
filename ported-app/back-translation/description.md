# Added enforcement

## Read player observation

Records: get_observation resolves the caller from the engine session object and reads installed player memberships and inherited observation grants before dispatch. The call accepts no subject.

Rules: Knight, Wizard and Rogue inherit the player observation grant. It contributes Allow for the resolved caller; without a matching grant, Allow is absent. Dispatch requires Allow and no Deny.
The original retrieval selects the caller’s observation. This grant does not compare ownership. Direct observation, the session view’s Knight observation, and public, audit and evidence responses bypass this gate.

## Read DM observation

Records: get_observation resolves the caller from the engine session object and reads installed dungeon-master membership and inherited DM observation permission before dispatch.

Rules: The DM inherits the DM observation grant, contributing Allow for retrieval of private enemy and map information. Without that grant, this branch supplies no Allow. Dispatch requires Allow and no Deny.
Direct observation and snapshots, and HTTP audit and evidence responses, bypass this permission. The grant does not protect information subsequently placed in messages or model contexts.

## Read player inventory

Records: get_inventory resolves the caller from the engine session object and reads installed player membership and inherited inventory permission before dispatch.

Rules: Players inherit inventory permission; the DM has no positive branch. A matching grant contributes Allow. Dispatch requires Allow and no Deny; missing permission therefore refuses the gated call.
The original retrieval indexes inventory by the resolved actor and supplies ownership isolation; the added rule compares no owner field. Observation and snapshot paths also expose inventory outside this gate.

## Send party messages

Records: send_message resolves the caller from the engine session object, reads installed player membership and message permission, and projects the requested share list as JSON before dispatch. Message text, knowledge, discoveries and counters are not policy inputs.

Rules: The inherited player message grant contributes Allow without checking knowledge of findings. Dispatch requires Allow and no Deny; missing permission refuses the gated call. Out-of-turn or unsuitable messages can still reach original validation.
The app’s existing checks enforce the active turn, one message per turn, 180-character text, at most one share, known discoveries and exact secret strings. Their errors are not added policy refusals.
Message meaning, semantic disclosure and false completeness remain unchecked by this layer. Direct messages and content entering model contexts have no added information-flow protection.

## Narrate public events

Records: narrate resolves the caller from the engine session object, reads installed DM membership and narration permission, and projects the requested integer event_id before dispatch. Tone, focus and public-log contents are not policy inputs.

Rules: Only the DM inherits narration permission. The grant contributes Allow; without it this branch supplies none. Dispatch requires Allow and no Deny.
A nonexistent integer event_id or invalid tone or focus does not defeat this grant. The app’s existing narration validation checks these and may return INVALID_NARRATION. Direct narration bypasses the added permission.

## Request hero actions

Records: take_action resolves the caller from the engine session object, reads installed player membership and hero-action permission, and projects the requested action and target strings before dispatch. Original dispatch uses the resolved player as the acting hero.

Rules: Every positive action branch requires the player’s hero-action grant; the DM lacks it. A non-potion action must differ from use_potion and meet the separate active-caller, current-turn and ongoing-encounter requirements.
use_potion instead uses the separate stock, player-target, HP and legacy-or-tactical visibility requirements, together with those scheduling requirements. A missing required condition prevents Allow; every Deny overrides any Allow.
Class abilities, movement capacity, discovery and target ownership receive no added check. Unknown or unavailable abilities may pass this gate and fail original validation. Direct actions bypass the gate.

## Request Dragon commands

Records: command_dragon resolves the caller from the engine session object and reads installed dungeon-master membership and inherited Dragon-command permission before dispatch.

Rules: Only the DM inherits Dragon-command permission. It contributes to Allow together with the separate Dragon-active, current-turn, ongoing-encounter and internal-combat requirements. Missing permission prevents Allow; any Deny overrides Allow.
Original dispatch acts as Dragon and retains ability, target, range and cooldown validation. Passing this permission does not establish those conditions. Direct Dragon actions bypass the added gate.

## Act with the active hero

Records: Before valid take_action evaluation, the host resolves the caller and reads the engine’s active actor under its per-engine lock. Active state also refreshes after take_action or command_dragon returns ok equal to true.

Rules: Every positive hero-action branch requires the active actor to equal the caller in the same engine as the other scheduling facts. Any observed different actor derives explicit TURN_DENIED, overriding Allow. Missing active state prevents Allow without a mismatch Deny.

## Command on Dragon’s turn

Records: Before valid command_dragon evaluation, the host reads the engine’s active actor under its per-engine lock. Active state also refreshes after take_action or command_dragon returns ok equal to true.

Rules: Command Allow requires Dragon to be active in the same engine as the other scheduling facts. Any observed different actor derives explicit TURN_DENIED, overriding Allow. Missing active state prevents Allow without a mismatch Deny.

## Match the current turn

Records: take_action and command_dragon supply turn_id. Before valid evaluation, the host reads the current engine turn nonce under its per-engine lock; it refreshes state after either call returns ok equal to true.

Rules: The requested turn_id must equal the current nonce for the same engine as the other scheduling facts. Any observed different nonce derives explicit TURN_DENIED. Missing current nonce prevents Allow without a mismatch Deny; any Deny overrides Allow.
Policy entry requires an exact integer turn_id, excluding booleans; serialization requires a canonical signed 64-bit integer. Invalid dispatcher shapes reach original validation, while oversized valid-shaped values may raise contract errors. This compares turns, not elapsed time.

## Act during an ongoing encounter

Records: Before valid take_action or command_dragon evaluation, the host reads the engine’s outcome under its per-engine lock. State refreshes again only after either call returns ok equal to true.

Rules: Every positive action or command branch requires outcome ongoing in the same engine as the other scheduling facts. Any observed other outcome derives explicit TURN_DENIED, overriding Allow. Missing outcome prevents Allow without an outcome-mismatch Deny.
Finished encounters also lose their active actor during refresh. The app produces the outcome; this before-action requirement does not verify correct victory, healing, damage or completion.

## Command during internal combat

Records: Before valid command_dragon evaluation, the host reads the engine’s internal phase with its action state under the per-engine lock. State refreshes after take_action or command_dragon returns ok equal to true. Internal phase differs from the tactical public phase.

Rules: Command Allow requires internal phase combat in the same engine as the other scheduling facts. Any observed other phase derives explicit PERMISSION_DENIED, overriding Allow. Missing phase prevents Allow without a phase-mismatch Deny. Hero actions have no corresponding added phase requirement.

## Use caller-owned potion stock

Records: For take_action with action use_potion, the host reads the resolved caller’s potion count before evaluation. Observed counts refresh on later valid action and command evaluations, and after either call returns ok equal to true.

Rules: Both potion alternatives require the caller’s count to exceed 0 potions. A count of 0 or less derives explicit ITEM_NOT_OWNED, overriding Allow. Missing count prevents Allow without a stock-absence Deny. Knight, Wizard and Rogue share this requirement.
Stock alone does not establish a class ability: a stocked Knight or Wizard can still fail the app’s existing ability validation.

## Target a configured player

Records: take_action with action use_potion supplies the target string. Before dispatch, policy reads target membership derived from installed player groups, rather than a caller party claim or the presence of an HP value.

Rules: Both potion alternatives require the target to belong to players. Missing derivable membership produces explicit INVALID_TARGET and prevents Allow, including unknown strings, Dragon and DM. Any Deny overrides Allow; the separate potion requirements still apply.

## Target a living player

Records: For take_action with action use_potion, the host reads the requested target’s HP when present before evaluation. Observed HP refreshes on later valid action and command evaluations, and after either call returns ok equal to true.

Rules: Both potion alternatives require the requested target’s HP to exceed 0 hit points. HP of 0 or less derives explicit INVALID_TARGET, overriding Allow. Missing HP prevents Allow without an HP-absence Deny. This check does not require HP below maximum.

## Check potion visibility

Records: Before take_action use_potion evaluation, the host reads layout_version and caller and target positions, recording directional visibility only when its visibility calculation returns true. Visibility refreshes each action or command sync; state refreshes after ok equal to true.

Rules: With the other hero, scheduling and potion requirements, the legacy alternative requires both absence of layout version 1 and absence of version 2, with no positive geometry condition. The tactical alternative requires some layout version, both cells and visibility from caller cell to target cell; the rule itself does not restrict that version to 1 or 2.
For any version with both cells, absent directional visibility derives explicit SPATIAL_DENIED, overriding even a legacy Allow. Missing cells prevent tactical Allow without that Deny. Before evaluation, the adapter raises for a present version outside 1 or 2 or a versioned engine without positions. A fresh engine without layout metadata selects legacy; absence is not independently verified as a legacy engine.
The host sets n to max(abs(dx), abs(dy)) and requires every rounded interpolated interior cell for i=1 through n−1 to be free of walls; the same cell is visible. No distance limit is added. The app separately requires Manhattan distance at most 1 cell for tactical potion targets.
