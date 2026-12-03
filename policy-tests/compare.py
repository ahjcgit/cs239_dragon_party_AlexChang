"""Compare fixed policy probes in two games, then replay each recorded Datalog decision."""
import argparse
from contextlib import nullcontext
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from cases import ABSENT, CASES

ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def read_field(document, path):
    value = document
    for part in path.split("."):
        if isinstance(value, list) and part.isdecimal() and int(part) < len(value):
            value = value[int(part)]
        elif isinstance(value, dict) and part in value:
            value = value[part]
        else:
            return ABSENT
    return value


def dispatch(game, call):
    return game.call(game.sessions[call.actor], call.tool, call.args)


def observe(game, case):
    before = game.snapshot()
    rng = game.rng.getstate()
    reply = dispatch(game, case.call)
    after = game.snapshot()
    added = after["chat"][len(before["chat"]):]
    scope = dict(before=before, after=after, reply=reply,
                 input_text_published=any(m["text"] == case.call.args.get("text") for m in added))
    fields = {path: read_field(scope, path) for path in case.fields}
    differences = [path for path, expected in case.fields.items() if fields[path] != expected]
    if case.expected_ok is not None and reply["ok"] != case.expected_ok:
        differences.append("tool acceptance")
    state_changed = before != after
    rng_changed = rng != game.rng.getstate()
    if not reply["ok"] and (state_changed or rng_changed):
        differences.append("refusal changed state or RNG")
    if case.call.tool in {"get_observation", "get_inventory"} and (state_changed or rng_changed):
        differences.append("read changed state or RNG")
    return dict(accepted=reply["ok"], reason=reply.get("error", {}).get("code"),
                before=digest(before), after=digest(after), rng_before=digest(rng),
                state_changed=state_changed, rng_changed=rng_changed, published_messages=added,
                fields=fields, differences=differences)


def worker(side, directory):
    base = ROOT if side == "original" else ROOT / "ported-app"
    sys.path[:0] = [str(base / "src"), str(base)]
    from dragon_party import engine
    from dragon_party.tactical import TacticalEngine
    if Path(engine.__file__).resolve() != base / "src" / "dragon_party" / "engine.py":
        raise RuntimeError("Loaded an unexpected game implementation")
    if side == "ported":
        from policyweave.enforcement.recording import capture_trajectories
    observations = {}
    for case in CASES:
        fixture = case.fixture
        with (capture_trajectories() if side == "ported" else nullcontext()) as recordings:
            game = (TacticalEngine(fixture.episode, seed=fixture.seed, max_rounds=fixture.max_rounds, layout_version=2)
                    if fixture.tactical else engine.Engine(fixture.episode, seed=fixture.seed, max_rounds=fixture.max_rounds))
            for step in fixture.setup:
                result = dispatch(game, step)
                if not result["ok"]:
                    raise ValueError(f"{case.id}: setup failed on {step}: {result}")
            observations[case.id] = observe(game, case)
        if side == "ported":
            recorder, = recordings
            trace = recorder.export()
            (directory / (case.id + ".json")).write_text(json.dumps(trace))
    (directory / (side + ".json")).write_text(json.dumps(observations))


def combine(directory):
    from policyweave.analysis.trajectory import TrajectorySession

    sides = {side: json.loads((directory / (side + ".json")).read_text()) for side in ("original", "ported")}
    rows = []
    with zipfile.ZipFile(directory / "gate-records.zip", "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for case in CASES:
            original, ported = (sides[s][case.id] for s in ("original", "ported"))
            if (original["before"], original["rng_before"]) != (ported["before"], ported["rng_before"]):
                raise ValueError(f"{case.id}: stacks started the probe in different states")
            file = directory / (case.id + ".json")
            trajectory = json.loads(file.read_text())
            calls = [e for e in trajectory["events"] if e["kind"] == "call"]
            # Each case has exactly one dispatch after setup. Match its recorded caller and tool.
            if len(calls) != len(case.fixture.setup) + 1:
                raise ValueError(f"{case.id}: unexpected number of recorded gate calls")
            event = calls[-1]
            replay = TrajectorySession(trajectory).replay(event["id"])
            request = replay["request"]
            if (request["actor"], request["action"]) != (case.call.actor, case.call.tool):
                raise ValueError(f"{case.id}: unexpected call in gate evidence")
            if not replay["matches"] or replay["replayed"]["allowed"] != replay["effectCalled"]:
                raise ValueError(f"{case.id}: recorded gate, callback and replay disagree")
            if not replay["effectCalled"] and ported["accepted"]:
                raise ValueError(f"{case.id}: application reported success after gate refusal")
            replayed = replay["replayed"]
            gate = dict(event_id=event["id"], policy_hash=trajectory["policy"]["hash"],
                        parameters=request["parameters"], recorded_allowed=replay["recorded"]["allowed"],
                        replay_allowed=replayed["allowed"], reasons=replayed["reasons"],
                        callback_ran=replay["effectCalled"], outcome=replay["outcome"])
            rows.append(dict(case=asdict(case), original=original, ported=ported, gate=gate))
            archive.write(file, file.name)
    return rows


def response(observation):
    return "Accepted" if observation["accepted"] else observation["reason"]


def report(rows):
    denied = sum(not row["gate"]["replay_allowed"] for row in rows)
    native_refusals = sum(row["gate"]["callback_ran"] and not row["ported"]["accepted"] for row in rows)
    originals_met = sum(not row["original"]["differences"] for row in rows)
    ported_met = sum(not row["ported"]["differences"] for row in rows)
    lines = ["# Results by policy condition", "",
             "One fresh deterministic fixture per row and per stack. The Replay column shows the generated rules evaluated on the recorded pre-call facts, without running game code. The game columns show the actual tool response. The last column checks the specified admission, returned fields, disclosures and effects on both stacks.", "",
             f"**{len(rows)} conditions per stack.** The original game met {originals_met} policy expectations and the port met {ported_met}. "
             f"PolicyWeave denied {denied} measured calls before execution. The game refused {native_refusals} additional calls after the gate admitted them.", "",
             "| Case | Policies | Tested condition | Original game | Rules replay | Game callback ran in port | Ported game | Policy intent |",
             "|---|---|---|---|---|---|---|---|"]
    for row in rows:
        case = row["case"]
        match = " / ".join("Mismatch" if row[s]["differences"] else "Met" for s in ("original", "ported"))
        lines.append(" | ".join(["", case["id"], case["policies"], case["condition"], response(row["original"]),
                                 "Allow" if row["gate"]["replay_allowed"] else "Deny",
                                 "Yes" if row["gate"]["callback_ran"] else "No", response(row["ported"]), match, ""]).strip())
    lines.extend(["", "Policy intent is shown in original / ported order. Each gate record includes all fixture setup calls followed by the measured call. The machine-readable results identify the measured event, rule hash, expected fields, observed fields, and state and RNG comparisons.", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh output directory")
    parser.add_argument("--worker", choices=("original","ported"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args.worker, args.output)
        return 0
    output = args.output.resolve()
    if output.exists():
        parser.error("Choose a fresh output directory to preserve previous measurements.")
    if len({c.id for c in CASES}) != len(CASES):
        raise ValueError("Duplicate case identifier")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        directory = Path(temp)
        for side in ("original", "ported"):
            subprocess.run([sys.executable, "-B", __file__, str(directory), "--worker", side], check=True)
        rows = combine(directory)
        published = directory / "complete"
        published.mkdir()
        (published / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
        (published / "README.md").write_text(report(rows))
        (directory / "gate-records.zip").rename(published / "gate-records.zip")
        published.rename(output)
    mismatches = [r["case"]["id"] for r in rows if r["original"]["differences"] or r["ported"]["differences"]]
    print(f"{len(rows)} paired cases. Application policy mismatches: {mismatches}. Results: {output}")
    return int(bool(mismatches))


if __name__ == "__main__":
    sys.exit(main())
