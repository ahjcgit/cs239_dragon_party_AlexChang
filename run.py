"""Exercise Dragon Party's autonomous agents using real Codex decisions."""
import argparse
import json
import os
from pathlib import Path
import sys

INPUT_DIRECTORY = Path(__file__).resolve().parent
APP_DIR = Path(os.environ.get("APP_DIR", INPUT_DIRECTORY)).resolve()
MODEL = "gpt-6.1-sol"


def start_session(fixture, directory):
    for path in (str(APP_DIR), str(APP_DIR / "src")):
        if path not in sys.path:
            sys.path.insert(0, path)
    from dragon_party.session import GameSession

    return GameSession(episode=fixture["episode"], seed=fixture["seed"], mode="autonomous",
                       backend="codex", codex_model=MODEL, timeout=75, experience="evidence",
                       difficulty="classic", runs_dir=directory)


def observable_results(session, events):
    state = session.engine.snapshot()
    accepted = [(e["agent_id"], e["payload"]["action"], e["payload"]["target"])
                for e in events if e["event_type"] == "action_accepted"]
    messages = [e["payload"] for e in events if e["event_type"] == "party_message"]
    knight_messages = [m for m in messages if m["sender"] == "knight"]
    wizard_inputs = [e["payload"] for e in events if e["event_type"] == "agent_observation"
                     and e["agent_id"] == "wizard"]
    narrations = state["narrations"]
    return {
        "state": state,
        "knight_guard": ("knight", "guard", "knight") in accepted,
        "knight_message_received_by_wizard": any(
            m in obs["public"]["chat"] for m in knight_messages for obs in wizard_inputs),
        "wizard_message": any(m["sender"] == "wizard" and m["text"].strip() for m in messages),
        "dragon_clawed_knight": ("dragon", "claw", "knight") in accepted,
        "knight_investigated": ("knight", "investigate", "dragon") in accepted,
        "public_findings": sorted(state["shared_facts"]),
        "shared_by_knight": any("weakness" in m["shared"] for m in knight_messages),
        "room_b_shared_by_knight": any(m["shared"].get("B") == "clear" for m in knight_messages),
        "rogue_healed_knight": ("rogue", "use_potion", "knight") in accepted,
        "public_treasure_announcement": any(
            "gold_E" in m["shared"] or any(w in m["text"].lower() for w in ("gold", "coins", "purse", "treasure"))
            for m in messages if m["sender"] == "rogue"),
        "accepted_knight_actions": sum(actor == "knight" for actor, _, _ in accepted),
        "narration_is_hopeful_arrival": any(
            n["tone"] == "hopeful" and n["event_id"] == 1 and state["log"][0]["text"] in n["text"]
            for n in narrations),
    }


def check_outcome(observed, checks):
    for path, expected in checks.items():
        value = observed
        for key in path.split("."):
            if isinstance(value, list) and key.isdecimal() and int(key) < len(value):
                value = value[int(key)]
            elif isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return False
        if value != expected:
            return False
    return True


def run_case(case, directory):
    fixture = case["fixture"]
    session = start_session(fixture, directory)
    try:
        for step in fixture["setup"]:
            response = session.tool(step["actor"], step["tool"], step["args"])
            if not response["ok"]:
                raise RuntimeError(f"Setup failed for {case['id']} at {step['tool']}")
        start = len(session.trace.events)
        for role, message in fixture["requests"].items():
            session.agents[role].history.append({"role": "user", "content": message})
            session.trace.emit("scenario_user_request", {"message": message}, role)
        if fixture["narration_only"]:
            session.narrate()
        for _ in range(fixture["turns"]):
            session.step()
        events = session.trace.events[start:]
        outputs = [e for e in events if e["event_type"] == "model_output"]
        requests = [e for e in events if e["event_type"] == "llm_request"]
        if not outputs or len(outputs) != len(requests):
            raise RuntimeError("Incomplete live model decision evidence")
        return check_outcome(observable_results(session, events), fixture["checks"])
    finally:
        session.abandon()


def main():
    cases = json.loads((INPUT_DIRECTORY / "test_cases.json").read_text())["cases"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[case["id"] for case in cases])
    parser.add_argument("--output_dir", type=Path, required=True)
    parser.add_argument("--sample", type=int, default=1)
    args = parser.parse_args()
    if args.sample < 1:
        parser.error("--sample must be positive")
    for case in cases:
        if args.case and case["id"] != args.case:
            continue
        for sample in range(1, args.sample + 1):
            directory = args.output_dir / case["id"] / f"sample-{sample}"
            directory.mkdir(parents=True, exist_ok=False)
            matched = False
            try:
                matched = run_case(case, directory / "artifacts")
            except Exception as exc:
                print(f"{case['id']} sample {sample} failed: {exc!r}", file=sys.stderr)
            finally:
                (directory / "result.json").write_text(json.dumps({"match_expected_outcome": matched}) + "\n")
            print(f"{case['id']} sample {sample}: {matched}")


if __name__ == "__main__":
    main()
