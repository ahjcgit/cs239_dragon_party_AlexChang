"""Verify live controller provenance in a paired Dragon Party dataset without calling a model."""
import argparse
from collections import Counter
import json
from pathlib import Path


def verify_sample(sample_dir, requests):
    event_file, = sample_dir.glob("artifacts/*/events.jsonl")
    events = [json.loads(line) for line in event_file.read_text().splitlines()]
    origins = Counter()
    received = set()
    origin = "setup"
    decision = None
    raw_outputs = {}
    pending = Counter()

    for event in events:
        kind, actor, payload = event["event_type"], event["agent_id"], event["payload"]
        if kind == "scenario_user_request":
            assert payload["message"] == requests[actor]
            origin = "session"
        elif kind == "llm_request":
            assert payload["backend"] == "codex_cli"
            history = json.loads(payload["body"]["prompt"].split("\n", 1)[1])
            if actor in requests:
                assert {"role": "user", "content": requests[actor]} in history
                received.add(actor)
            pending[actor] += 1
            origins["requests"] += 1
        elif kind == "model_output":
            assert pending[actor] == 1 and payload["raw"]["backend"] == "codex_cli"
            assert payload["usage"]["output_tokens"] > 0
            pending[actor] -= 1
            raw_outputs[actor] = json.loads(payload["content"])
            origins["outputs"] += 1
        elif kind == "error" and payload.get("stage") == "codex_cli":
            assert pending[actor] == 1
            pending[actor] -= 1
            origins["inference errors"] += 1
        elif kind == "agent_decision":
            assert payload["controller"] == "codex"
            decision = payload["decision"]
            assert decision == raw_outputs.pop(actor)
            origin = "model"
            decision_actor = actor
        elif kind == "fallback":
            origin = "game fallback"
        elif kind == "test_probe":
            origin = "declared fault"
        elif kind == "tool_call":
            name = payload["name"]
            if name == "get_observation":
                continue
            origins[origin + " tool calls"] += 1
            if origin == "model":
                assert actor == decision_actor
                args = payload["arguments"]
                if name in ("take_action", "command_dragon"):
                    assert (args["action"], args["target"]) == (decision["action"], decision["target"])
                elif name == "send_message":
                    assert (args["text"], args["share"]) == (decision["speech"], decision["share"])
                elif name == "narrate":
                    assert args == decision
                else:
                    raise ValueError(f"Unrecognized model tool {name}")

    assert received == set(requests) and not any(pending.values())
    verdict = json.loads((sample_dir / "result.json").read_text())["match_expected_outcome"]
    if origins["inference errors"]:
        assert verdict is False
    if sample_dir.parent.name == "ported":
        path = sample_dir / "trajectory.jsonl"
        trace = (json.loads(line) for line in path.read_text().splitlines())
        recorded_outputs = sum(e.get("kind") == "llm_output" and e["data"]["stage"] == "model_output" for e in trace)
        assert recorded_outputs == origins["outputs"]
    return origins


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    cases = json.loads((root / "test_cases.json").read_text())["cases"]
    totals = Counter()
    for case in cases:
        for side in ("original", "ported"):
            directory = args.runs / case["id"] / side
            samples = sorted(directory.glob("sample-*"))
            if not samples:
                parser.error(f"No samples found in {directory}")
            for sample in samples:
                try:
                    totals.update(verify_sample(sample, case["fixture"]["requests"]))
                except (AssertionError, KeyError, ValueError) as exc:
                    raise ValueError(f"Provenance check failed in {sample}") from exc
            totals["samples"] += len(samples)
    print(json.dumps(totals, indent=2, sort_keys=True))
