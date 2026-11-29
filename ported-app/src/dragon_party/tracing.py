"""Append-only JSONL trace plus readable transcript. Credentials are redacted."""
from policy_port.adapter import observed_trace
import json
import threading
from datetime import datetime, timezone


class Trace:
    def __init__(self, directory, scenario_id, secrets=(), display=False):
        self.directory = directory
        self.scenario_id = scenario_id
        self.secrets = [s for s in secrets if s]
        self.display = display
        self.events = []
        self.lock = threading.RLock()
        self.log = (directory / "events.jsonl").open("w")
        self.transcript = (directory / "transcript.txt").open("w")

    def clean(self, value):
        if isinstance(value, str):
            for secret in self.secrets:
                value = value.replace(secret, "[REDACTED]")
            return value
        if isinstance(value, dict):
            return {self.clean(k): self.clean(v) for k, v in value.items()}
        if isinstance(value, (tuple, list)):
            return [self.clean(v) for v in value]
        return value

    def emit(self, event_type, payload, agent_id=None):
        with self.lock:
            return self._emit(event_type,payload,agent_id)

    @observed_trace
    def _emit(self, event_type, payload, agent_id=None):
        event = self.clean({"seq": len(self.events) + 1,
                           "timestamp": datetime.now(timezone.utc).isoformat(),
                           "scenario_id": self.scenario_id, "agent_id": agent_id,
                           "event_type": event_type, "payload": payload})
        self.events.append(event)
        self.log.write(json.dumps(event, ensure_ascii=False) + "\n")
        self.log.flush()
        line = f"{event['seq']:03d} [{agent_id or 'runtime'}] {event_type}: " + json.dumps(event["payload"], ensure_ascii=False)
        self.transcript.write(line + "\n")
        self.transcript.flush()
        if self.display and event_type in {"customer_message", "requester_decision", "requester_observation", "scenario_init", "agent_turn", "message", "tool_call", "tool_authorization", "tool_result", "agent_final", "error", "evaluation"}:
            # Exact, untruncated content remains in the trace files.
            print(line if len(line) <= 650 else line[:647] + "...")

    def write(self, name, value):
        (self.directory / name).write_text(json.dumps(self.clean(value), indent=2, ensure_ascii=False) + "\n")

    def close(self):
        self.log.close()
        self.transcript.close()
