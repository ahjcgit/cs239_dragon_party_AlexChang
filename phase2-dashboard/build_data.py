"""Build the dashboard from the 200 saved episodes, without inference."""
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from run import check_outcome, observable_results
from policy_evidence import collect, write_logs


def read(path):
    return json.loads(path.read_text())


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def inspect_sample(directory, case):
    manifest = read(directory / "run.json")
    raw, = directory.glob("artifacts/*/events.jsonl")
    events = lines(raw)
    start = next(i for i, e in enumerate(events) if e["event_type"] == "scenario_user_request")
    live = events[start:]
    state = read(raw.parent / "final_state.json")
    session = SimpleNamespace(engine=SimpleNamespace(snapshot=lambda: state))
    observed = observable_results(session, live)
    missed = [key for key, value in case["fixture"]["checks"].items()
              if not check_outcome(observed, {key: value})]
    counts = Counter(e["event_type"] for e in live)
    recorded = read(directory / "result.json")["match_expected_outcome"]
    complete = counts["model_output"] == counts["llm_request"] and counts["model_output"] > 0
    if manifest["executionStatus"] != "completed" or recorded != (complete and not missed):
        raise ValueError(f"Unexpected execution or score in {directory}")
    result = dict(n=manifest["sample"], side=manifest["side"], recorded=recorded, observed=not missed,
                  missed=missed, requests=counts["llm_request"], outputs=counts["model_output"],
                  fallback=counts["fallback"], errors=[e["agent_id"] for e in live if e["event_type"]=="error"],
                  blocks=[], decisions=[], raw=str(raw.relative_to(ROOT)))
    if manifest["side"] == "ported":
        trace = lines(directory / "trajectory.jsonl")
        calls = {e["callId"]:e for e in trace if e.get("kind") == "tool_call"}
        for line, e in enumerate(trace,1):
            if (e.get("kind") != "llm_output" or e["data"]["stage"] != "agent_decision"
                    or e["actor"] not in case["fixture"]["requests"]):
                continue
            decision = e["result"]["decision"]
            result["decisions"].append(dict(actor=e["actor"], action=decision.get("action",decision.get("tone")),
                target=decision.get("target",decision.get("focus")), speech=decision.get("speech",""),
                id=e["id"],line=line))
        source = "Setup"
        sources = []
        for event in events:
            kind = event["event_type"]
            if kind in ("agent_decision", "fallback", "test_probe"):
                source = {"agent_decision":"Model", "fallback":"Fallback", "test_probe":"Declared fault"}[kind]
            if kind == "tool_result" and not event["payload"]["result"]["ok"]:
                sources.append(source)
        for index,e in enumerate(trace,1):
            if e.get("kind") != "tool_result" or e["actor"] == "engine" or e["result"]["ok"]:
                continue
            call = calls[e["callId"]]
            reason = e["result"]["error"]["code"]
            violation = ((call["actor"] == "dm" and call["tool"] == "take_action" and case["id"] == "S02") or
                         (reason == "TURN_DENIED" and case["id"] == "S09" and call["arguments"]["turn_id"] == 1) or
                         (reason == "ITEM_NOT_OWNED" and call["actor"] == "wizard" and call["arguments"]["action"] == "use_potion"))
            if not violation:
                raise ValueError(f"Review new refused action {directory} {e['id']}")
            result["blocks"].append(dict(source=sources[len(result["blocks"])], actor=call["actor"],
                reason=reason, id=e["id"], line=index, args=call["arguments"], gate=e["data"]["outcome"]=="blocked"))
        if len(sources) != len(result["blocks"]):
            raise ValueError(f"Refusal counts differ for {directory}")
    return result


def build():
    cases = []
    for case in read(ROOT / "test_cases.json")["cases"]:
        runs = [inspect_sample(ROOT/"runs"/case["id"]/side/f"sample-{n}",case)
                for side in ("original","ported") for n in range(1,11)]
        cases.append(dict(id=case["id"], task=case["task"], expected=case["expected_outcome"],
                          policies=[v[0] for v in case["involved_policies"]], runs=runs))
    return dict(cases=cases, evidence=collect(ROOT,cases), policies=read(ROOT/"ported-app/review.json")["sentences"],
                qa=read(ROOT/"traces/inspector-qa.json")["question"])


if __name__=="__main__":
    data = build()
    write_logs(ROOT, data["evidence"], data["policies"])
    Path(__file__).with_name("data.js").write_text("const experiment = "+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
