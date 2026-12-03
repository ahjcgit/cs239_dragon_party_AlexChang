"""Recompute functional grades from the submitted game observations."""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from run import check_outcome, observable_results


def load(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-results", action="store_true",
                        help="Apply the regrade to result.json only after validating the full batch.")
    args = parser.parse_args()
    changes = []
    totals = [0, 0]
    cases = load(ROOT / "test_cases.json")["cases"]
    for case in cases:
        scores = []
        for index, side in enumerate(("original", "ported")):
            side_score = 0
            for sample in range(1, 11):
                directory = ROOT / "runs" / case["id"] / side / f"sample-{sample}"
                manifest = load(directory / "run.json")
                if (manifest["case"], manifest["side"], manifest["sample"], manifest["executionStatus"]) != (
                        case["id"], side, sample, "completed"):
                    raise ValueError(f"Unexpected execution manifest in {directory}")
                log, = directory.glob("artifacts/*/events.jsonl")
                events = [json.loads(line) for line in log.read_text().splitlines()]
                start = next(i for i, e in enumerate(events) if e["event_type"] == "scenario_user_request")
                state = load(log.parent / "final_state.json")
                recorded = SimpleNamespace(engine=SimpleNamespace(snapshot=lambda: state))
                matched = check_outcome(observable_results(recorded, events[start:]), case["fixture"]["checks"])
                result = directory / "result.json"
                old = load(result)
                if set(old) != {"match_expected_outcome"} or type(old["match_expected_outcome"]) is not bool:
                    raise ValueError(f"Invalid result in {directory}")
                if matched != old["match_expected_outcome"]:
                    changes.append((result, matched))
                side_score += matched
            scores.append(side_score)
            totals[index] += side_score
        print(f"{case['id']}    {scores[0]:2}/10    {scores[1]:2}/10")
    print(f"Total  {totals[0]}/100   {totals[1]}/100 (original, ported)")
    if changes and not args.write_results:
        raise SystemExit(f"{len(changes)} saved results disagree with the functional checks")
    for path, value in changes:
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps({"match_expected_outcome": value}, indent=2))
        tmp.replace(path)
    if changes:
        print(f"Updated {len(changes)} functional verdicts.")


if __name__ == "__main__":
    main()
