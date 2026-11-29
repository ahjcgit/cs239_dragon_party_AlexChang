"""Run one or more Dragon Party scenarios through the original agent tool interface."""

import argparse
import json
import os
from pathlib import Path
import signal
import sys
from tempfile import NamedTemporaryFile

INPUT_DIRECTORY = Path(__file__).resolve().parent
APP_DIR = Path(os.environ.get("APP_DIR", INPUT_DIRECTORY)).resolve()
SAMPLE_TIMEOUT_SECONDS = 60
MISSING = object()


def start_game(fixture):
    for path in (str(APP_DIR), str(APP_DIR / "src")):
        if path not in sys.path:
            sys.path.insert(0, path)
    from dragon_party.engine import Engine

    return Engine(scenario=fixture["episode"], seed=fixture["seed"], difficulty="classic")


def dispatch(game, step):
    return game.call(game.sessions[step["actor"]], step["tool"], step["args"])


def lookup(record, path):
    for key in path.split("."):
        if isinstance(record, list):
            if not key.isdecimal() or int(key) >= len(record):
                return MISSING
            record = record[int(key)]
        elif isinstance(record, dict) and key in record:
            record = record[key]
        else:
            return MISSING
    return record


def run_case(case):
    fixture = case["fixture"]
    game = start_game(fixture)
    for step in fixture["setup"]:
        response = dispatch(game, step)
        if not response["ok"]:
            raise RuntimeError(f"Setup failed at {step['tool']}: {response['error']['code']}")
    responses = [dispatch(game, step) for step in fixture["steps"]]
    for response in responses:
        if not response["ok"]:
            print(f"{case['id']} request refused: {response['error']['code']}", file=sys.stderr)
            return False
    observed = {"responses": responses, "state": game.snapshot()}
    for path, expected in fixture["equals"].items():
        if lookup(observed, path) != expected:
            print(f"{case['id']} expected value differs at {path}", file=sys.stderr)
            return False
    for path in fixture["absent"]:
        if lookup(observed, path) is not MISSING:
            print(f"{case['id']} unexpected value at {path}", file=sys.stderr)
            return False
    return True


def timed_out(signum, frame):
    raise TimeoutError(f"Sample exceeded {SAMPLE_TIMEOUT_SECONDS} seconds")


def save_result(directory, matched):
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=directory, delete=False, encoding="utf-8") as f:
        json.dump({"match_expected_outcome": matched}, f)
        f.write("\n")
    os.replace(f.name, directory / "result.json")


def main():
    cases = json.loads((INPUT_DIRECTORY / "test_cases.json").read_text())["cases"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[case["id"] for case in cases])
    parser.add_argument("--output_dir", type=Path, required=True)
    parser.add_argument("--sample", type=int, default=1)
    args = parser.parse_args()
    if args.sample < 1:
        parser.error("--sample must be positive")
    signal.signal(signal.SIGALRM, timed_out)
    for case in cases:
        if args.case and case["id"] != args.case:
            continue
        for sample in range(1, args.sample + 1):
            signal.alarm(SAMPLE_TIMEOUT_SECONDS)
            try:
                matched = run_case(case)
            except Exception as exc:
                print(f"{case['id']} sample {sample}: {exc!r}", file=sys.stderr)
                matched = False
            finally:
                signal.alarm(0)
            save_result(args.output_dir / case["id"] / f"sample-{sample}", matched)
            print(f"{case['id']} sample {sample}: match_expected_outcome={matched}")


if __name__ == "__main__":
    main()
