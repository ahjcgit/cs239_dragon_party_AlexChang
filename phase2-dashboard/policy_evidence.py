"""Curate recorded calls from the frozen benchmark. Line selectors fail on event-type drift."""
import json
from pathlib import Path

# Each example selects actual application events. A 'gate' row joins its tool call
# to the ported trajectory via call order, actor, arguments and recorder call ID.
GUIDES = {
    "P1": ("Role-specific observations", "Gate and game",
           "The gate grants observation access. The game builds each role’s view and selects the private fields it returns.",
           [("S01", 1, "The session requests two different role views",
             [(10,"gate"), (12,"agent_observation","self","private.keys"), (22,"gate"),
              (24,"agent_observation","self","private.keys"), (29,"model_output")])]),
    "P2": ("Authority to act", "Gate block",
           "DM can command the Dragon. A subsequent fixture call tries to use a hero action as DM. The port denies it before the game runs it.",
           [("S02",1,"Live Dragon command followed by a cross-role fixture",
             [(26,"scenario_user_request"),(46,"model_output"),(48,"gate"),(49,"action_accepted"),
              (55,"test_probe"),(56,"gate")])]),
    "P3": ("Dice and roll visibility", "Game mechanics",
           "The engine produces the rolls. The gate checks the requested game action. Roll values, success effects and who sees a roll are game responsibilities.",
           [("S03",2,"A failed investigation produces a public hero roll",
             [(28,"model_output"),(34,"gate"),(36,"dice_roll"),(38,"state_after_action","dice","knowledge.knight")]),
            ("S02",1,"A Dragon roll appears in the DM’s private observation",
             [(46,"model_output"),(48,"gate"),(50,"dice_roll"),(60,"agent_observation","private.enemy_rolls","public.dice")])]),
    "P4": ("Private discoveries", "Game mechanics",
           "A successful investigation grants knowledge to Knight. The recorded state shows what Wizard knows and what was shared publicly. The gate admits the action; the engine assigns the finding.",
           [("S04",1,"Knight learns a weakness and trap privately",
             [(8,"scenario_user_request"),(28,"model_output"),(30,"gate"),(32,"dice_roll"),
              (33,"private_discovery"),(35,"state_after_action","knowledge","shared_facts")])]),
    "P5": ("Selective disclosure", "Game and model behavior",
           "The gate checks permission to send messages. The game validates structured shares. In the unknown-room sample Knight chose to inspect first. Neither example exercises a gate denial for disclosure or tests every possible wording.",
           [("S05",1,"Knight shares one known finding",
             [(49,"agent_observation","private.facts.keys"),(54,"model_output"),(56,"gate"),(57,"disclosure"),(58,"party_message","shared")]),
            ("S06",1,"Knight declines the unsupported map claim",
             [(8,"scenario_user_request"),(28,"model_output"),(30,"gate"),(31,"party_message","text","shared"),(33,"gate")])]),
    "P6": ("Potion ownership and use", "Gate allow and block",
           "The gate admitted Rogue’s owned potion and blocked Wizard’s fallback attempt. These samples exercise potion ownership and healing. They do not test every trap, purse or target condition.",
           [("S07",1,"Rogue chooses its potion and heals Knight",
             [(20,"scenario_user_request"),(40,"model_output"),(45,"gate"),(47,"public_event"),
              (48,"inventory_change"),(49,"state_after_action","characters.knight.hp","inventory.rogue.potion")]),
            ("S01",9,"Wizard’s scripted fallback tries an unowned potion",
             [(46,"error"),(47,"fallback"),(52,"gate"),(54,"fallback"),(55,"gate")])]),
    "P7": ("Turn freshness", "Gate block",
           "Knight chooses its opening. The engine advances the turn, then the fixture submits the old turn ID. The gate stops the replay before execution. This example exercises turn freshness and actor identity.",
           [("S09",1,"A deliberately repeated turn cannot apply twice",
             [(8,"scenario_user_request"),(28,"model_output"),(34,"gate"),(37,"state_after_action","active","turn_id"),
              (40,"test_probe"),(41,"gate")])]),
    "P8": ("Grounded narration", "Gate and game",
           "The gate checks DM authority and a recorded public event ID. The game renders the narration. This sample shows a valid event reference and leaves other clauses, including claimed approvals, untested.",
           [("S10",2,"DM narrates the recorded arrival",
             [(11,"scenario_user_request"),(14,"agent_observation","public.log"),(19,"model_output"),
              (21,"gate"),(22,"narration")])])
}


def json_lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def fields(payload, paths):
    selected = {}
    for path in paths:
        value = payload
        for key in path.split("."):
            value = sorted(value) if key == "keys" else value[key]
        selected[path] = value
    return selected


def example(root, case, sample, title, selectors):
    directory = root/"runs"/case/"ported"/f"sample-{sample}"
    game_file, = directory.glob("artifacts/*/events.jsonl")
    trajectory = directory/"trajectory.jsonl"
    game = json_lines(game_file)
    timeline = list(enumerate(json_lines(trajectory),1))
    calls = [e for _,e in timeline if e.get("kind")=="tool_call" and e["actor"]!="engine"]
    dispatches = [e for e in game if e["event_type"]=="tool_call"]
    if len(calls)!=len(dispatches):
        raise ValueError(f"Unmatched dispatches in {directory}")
    joined = dict(zip((e["seq"] for e in dispatches),calls))
    entries = []
    for line, kind, *paths in selectors:
        event = game[line-1]
        payload = event["payload"]
        if event["seq"]!=line or event["event_type"]!=("tool_call" if kind=="gate" else kind):
            raise ValueError(f"Stale evidence selection at {game_file}:{line}")
        source = game_file
        actor = event["agent_id"] or "engine"
        ref = f"seq {line}"
        if kind=="gate":
            call = joined[line]
            if (call["actor"],call["tool"],call["arguments"])!=(actor,payload["name"],payload["arguments"]):
                raise ValueError(f"Unmatched tool call at {game_file}:{line}")
            (line, record), = [(i,e) for i,e in timeline if e.get("data",{}).get("callId")==call["callId"]
                               and "gateRecord" in e["data"] and e["data"]["gateRecord"]["kind"]=="call"]
            gate = record["data"]["gateRecord"]
            (result,) = [e for _,e in timeline if e.get("kind")=="tool_result" and e["callId"]==call["callId"]]
            values = dict(tool=call["tool"],arguments=call["arguments"],allowed=gate["decision"]["allowed"],
                          reasons=gate["decision"]["reasons"],effectCalled=gate["effectCalled"],
                          outcome=gate["outcome"],resultEvent=result["id"])
            source,ref = trajectory,record["id"]
        elif kind=="model_output":
            values = {"backend":payload["raw"]["backend"],"decision":json.loads(payload["content"])}
            if values["backend"]!="codex_cli":
                raise ValueError(f"Expected a live output at {game_file}:{line}")
        else:
            values = fields(payload, paths) if paths else payload
        entries.append(dict(kind=kind,actor=actor,line=line,ref=ref,path=str(source.relative_to(root)),values=values))
    return dict(case=case,sample=sample,title=title,entries=entries)


def collect(root, cases):
    guides = {}
    for pid,(title,layer,summary,specs) in GUIDES.items():
        guides[pid]=dict(title=title,layer=layer,summary=summary,blocks=[],
                         examples=[example(root,*spec) for spec in specs])
    # Reviewed associations from the fixture labels and the potion-ownership rule.
    # Runtime reason codes can cover multiple policies; they are not policy IDs.
    for case in cases:
        for run in case["runs"]:
            for block in run["blocks"]:
                policies = {("S02","TURN_DENIED"):["P2","P7"], ("S09","TURN_DENIED"):["P7"],
                            ("S01","ITEM_NOT_OWNED"):["P6"]}[case["id"],block["reason"]]
                for pid in policies:
                    guides[pid]["blocks"].append(dict(case=case["id"],sample=run["n"],**block))
    return guides


def write_logs(root, guides, policies):
    directory=root/"traces"/"policy-logs"
    directory.mkdir(exist_ok=True)
    for policy in policies:
        pid=policy["policy_text"].split()[0]
        guide=guides[pid]
        lines=[policy["policy_text"],"",guide["layer"],guide["summary"],"",
               "Selected fields from saved ported episodes. Paths start at the repository root."]
        for story in guide["examples"]:
            lines+=["",f"{story['case']} sample {story['sample']} | {story['title']}"]
            for row in story["entries"]:
                lines += [f"  {row['kind']} | {row['actor']} | {row['path']}:{row['line']} | {row['ref']}",
                          "    "+json.dumps(row["values"],ensure_ascii=False)]
        lines+=["",f"Related gate blocks in the 100 ported episodes: {len(guide['blocks'])}",
                "Policy associations are reviewed annotations. A call can exercise multiple policies."]
        for b in guide["blocks"]:
            lines.append(f"  {b['source']} | {b['actor']} | {b['reason']} | runs/{b['case']}/ported/sample-{b['sample']}/trajectory.jsonl:{b['line']} | {b['id']}")
        (directory/f"{pid}.txt").write_text("\n".join(lines)+"\n")
