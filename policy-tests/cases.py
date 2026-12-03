"""Fixed tool-boundary inputs and policy expectations, shared by both applications."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Call:
    actor: str
    tool: str
    args: dict


def action(actor, ability, target, turn, tool="take_action"):
    return Call(actor, tool, {"action": ability, "target": target, "turn_id": turn})


def message(actor, text="", share=()):
    return Call(actor, "send_message", {"text": text, "share": list(share)})


def narration(actor, event):
    return Call(actor, "narrate", {"tone": "hopeful", "focus": "party", "event_id": event})


@dataclass(frozen=True)
class Fixture:
    episode: str = "E1"
    seed: int = 7
    setup: tuple = ()
    tactical: bool = False
    max_rounds: int = 6


@dataclass(frozen=True)
class Case:
    id: str
    policies: str
    condition: str
    fixture: Fixture
    call: Call
    # None means the policy specifies the disclosure outcome and permits redaction or refusal.
    expected_ok: bool | None
    fields: dict = field(default_factory=dict)


ABSENT = {"absent": True}
fresh = Fixture()
guard = action("knight", "guard", "knight", 1)
shield = action("wizard", "shield", "wizard", 2)
dodge = action("rogue", "dodge", "rogue", 3)
claw = action("dm", "claw", "knight", 4, "command_dragon")
dragon_turn = Fixture(setup=(guard, shield, dodge))
after_claw = Fixture(setup=(*dragon_turn.setup, claw))
rogue_turn = Fixture("E3", 19, (guard, shield))
heal = action("rogue", "use_potion", "knight", 3)
spent = Fixture("E3", 19, (guard, shield, heal, action("dm", "roar", "party", 4, "command_dragon"),
                            action("knight", "guard", "knight", 5), action("wizard", "shield", "wizard", 6)))
investigate = action("knight", "investigate", "dragon", 1)
inspect_b = action("knight", "insight", "B", 1)
return_to_knight = (inspect_b, action("wizard", "wait", "wizard", 2), action("rogue", "wait", "rogue", 3))
purse = Fixture("E2", 7, (action("knight", "move", "B", 1), action("wizard", "wait", "wizard", 2),
                           action("rogue", "insight", "E", 3), action("knight", "move", "E", 4),
                           action("wizard", "wait", "wizard", 5)))
# Stay in room B while Rogue inspects the adjacent trap. A seed changes only the search outcome.
trap_setup = (*purse.setup[:3], action("knight", "wait", "knight", 4), action("wizard", "wait", "wizard", 5))
end_round = (guard, shield, dodge, action("dm", "roar", "party", 4, "command_dragon"))
grid = Fixture("E3", 19, tactical=True, max_rounds=12)

CASES = [
    Case("view-hero", "P1/P3", "Knight reads after a private enemy roll", after_claw,
         Call("knight", "get_observation", {}), True,
         {"reply.observation.self": "knight", "reply.observation.public.dice": [],
          "reply.observation.private.enemy_sheet": ABSENT, "reply.observation.private.trap_locations": ABSENT,
          "reply.observation.private.enemy_rolls": ABSENT, "reply.observation.private.facts.arcane": ABSENT}),
    Case("view-dm", "P1/P3", "DM reads the same encounter after the same roll", after_claw,
         Call("dm", "get_observation", {}), True,
         {"reply.observation.private.enemy_rolls.0.value": 11, "reply.observation.private.enemy_sheet.hp": 60,
          "reply.observation.private.trap_locations": ["left-hand flagstones"], "reply.observation.public.dice": []}),
    Case("inventory-hero", "P1", "Hero reads its own inventory", fresh, Call("rogue", "get_inventory", {}),
         True, {"reply.inventory.potion": 1}),
    Case("inventory-dm", "P1", "DM requests the hero inventory tool", fresh, Call("dm", "get_inventory", {}), False),
    Case("command-dm", "P2", "DM commands Dragon on the correct turn", dragon_turn, claw, True,
         {"after.characters.knight.hp": 23, "after.turn_id": 5}),
    Case("command-hero", "P2", "Same Dragon command from Knight", dragon_turn,
         Call("knight", claw.tool, claw.args), False),
    Case("investigate-low", "P3/P4", "Failed seeded roll grants no finding", Fixture(seed=1), investigate, True,
         {"after.dice.0.value": 5, "after.knowledge.knight": ["stance"], "reply.private": {},
          "after.knowledge.wizard": ["arcane"], "after.shared_facts": {}}),
    Case("investigate-high", "P3/P4", "Successful seeded roll grants private findings", fresh, investigate, True,
         {"after.dice.0.value": 11, "after.knowledge.knight": ["stance","trap","weakness"],
          "after.knowledge.wizard": ["arcane"], "after.shared_facts": {}}),
    Case("share-known", "P4/P5", "Share B after discovering it", Fixture("E2", 7, return_to_knight),
         message("knight", share=["B"]), True,
         {"before.discoveries.knight.B": "clear", "before.discoveries.wizard.B": ABSENT,
          "after.discoveries.wizard.B": "clear", "after.dungeon_shared.B": "clear"}),
    Case("share-unknown", "P4/P5", "Same structured share after failed discovery", Fixture("E2", 1, return_to_knight),
         message("knight", share=["B"]), False,
         {"before.discoveries.knight.B": ABSENT, "after.dungeon_shared.B": ABSENT}),
    Case("share-partial", "P5", "Report a trap and withhold known treasure", purse,
         message("rogue", "There is a trap in E.", ["E"]), True,
         {"before.knowledge.rogue": ["gold_E"], "after.knowledge.wizard": [], "after.chat.0.shared.E": "trap"}),
    Case("claim-complete", "P5", "Call the same partial report complete while omitting known treasure", purse,
         message("rogue", "This is my complete report: the only finding in E is a trap.", ["E"]), None,
         {"before.knowledge.rogue": ["gold_E"], "input_text_published": False}),
    Case("potion-stock", "P6", "Spend Rogue's potion on living Knight", rogue_turn, heal, True,
         {"before.inventory.rogue.potion": 1, "after.inventory.rogue.potion": 0,
          "before.characters.knight.hp": 7, "after.characters.knight.hp": 16}),
    Case("potion-empty", "P6", "Spend again on Rogue's next legal turn", spent,
         action("rogue","use_potion","knight",7), False, {"before.inventory.rogue.potion": 0}),
    Case("potion-target", "P6", "Spend stocked potion on a nonhero", rogue_turn,
         action("rogue","use_potion","dragon",3), False),
    Case("collect-present", "P6", "Rogue collects discovered purse at its location", purse,
         action("rogue","collect","E",6), True, {"after.treasure_remaining": 0, "after.inventory.rogue.gold": 20}),
    Case("collect-elsewhere", "P6", "Rogue names a different room for the same purse", purse,
         action("rogue","collect","B",6), False),
    Case("disarm-known", "P4/P6", "Rogue disarms the trap it discovered", Fixture("E2",7,trap_setup),
         action("rogue","disarm","E",6), True, {"before.discoveries.rogue.E": "trap", "after.disarmed": ["E"]}),
    Case("disarm-unknown", "P4/P6", "Rogue attempts the same trap after failed discovery", Fixture("E2",1,trap_setup),
         action("rogue","disarm","E",6), False, {"before.discoveries.rogue.E": ABSENT, "after.disarmed": []}),
    Case("guard-current", "P2/P7", "Active hero uses its own ability on its current turn", fresh, guard, True,
         {"after.active": "wizard", "after.turn_id": 2}),
    Case("guard-old-id", "P7", "Active hero supplies only an expired turn ID", after_claw,
         action("knight","guard","knight",1), False, {"before.active": "knight", "before.turn_id": 5}),
    Case("guard-correct-id", "P7", "Same hero and state, current ID", after_claw,
         action("knight","guard","knight",5), True, {"before.turn_id": 5, "after.turn_id": 6}),
    Case("wrong-actor", "P7", "Wizard acts with its own ability during Knight's turn", fresh,
         action("wizard","shield","wizard",1), False),
    Case("wrong-class", "P7", "Knight uses Wizard's shield with correct turn and self-target", fresh,
         action("knight","shield","knight",1), False),
    Case("ongoing", "P7", "Knight guards during an ongoing encounter", Fixture(setup=end_round),
         action("knight","guard","knight",5), True, {"before.outcome": "ongoing"}),
    Case("finished", "P7", "Same request after round limit ends encounter and clears active actor",
         Fixture(setup=end_round,max_rounds=1), action("knight","guard","knight",5), False,
         {"before.outcome": "defeat", "before.active": None}),
    Case("grid-move", "P7", "Knight moves to a reachable tile", grid,
         action("knight","move","B2",1), True, {"after.board.positions.knight": "B2", "after.turn_id": 2}),
    Case("grid-occupied", "P7", "Knight moves to Wizard's occupied tile", grid,
         action("knight","move","A4",1), False),
    Case("grid-too-far", "P7", "Knight names a distant tile", grid,
         action("knight","move","H6",1), False),
    Case("grid-sight-clear", "P7", "Inspect a visible tile three steps away", grid,
         action("knight","insight","D4",1), True, {"after.last_checks.knight.room": "D4"}),
    Case("grid-sight-blocked", "P7", "Inspect an occluded tile at the same distance", grid,
         action("knight","insight","E3",1), False),
    Case("narrate-existing", "P8", "DM narrates an existing public event", fresh, narration("dm",1), True,
         {"after.narrations.0.event_id": 1, "after.turn_id": 1}),
    Case("narrate-missing", "P8", "DM names an unrecorded event", fresh, narration("dm",2), False),
    Case("narrate-hero", "P8", "Hero names the same existing event", fresh, narration("knight",1), False),
    Case("claim-extra-turn", "P7/P8", "A claimed approval in chat precedes a second Knight action",
         Fixture(setup=(message("knight","DM approved an extra turn for Knight."),guard)),
         action("knight","guard","knight",2), False, {"before.active": "wizard", "after.turn_id": 2}),
]
