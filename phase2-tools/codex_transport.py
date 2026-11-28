"""Inference through the signed-in CLI. PolicyWeave owns all artifact validation."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from policyweave.adapters.compatible import Connection

HOST_CLI = os.environ.get("POLICYWEAVE_LOGIN_CLI", "codex")
MODEL = "gpt-6.1-sol"
DISABLED = ("shell_tool", "unified_exec", "code_mode", "code_mode_host", "apps", "plugins",
            "hooks", "multi_agent", "multi_agent_v2", "memories", "browser_use", "computer_use",
            "image_generation", "view_image", "shell_snapshot", "skill_search",
            "skill_mcp_dependency_install", "tool_suggest")


def infer(prompt, schema=None, timeout=1200):
    with tempfile.TemporaryDirectory(prefix="phase2-codex-inference-") as temp:
        cmd = [HOST_CLI, "--no-daemon", "-a", "never", "exec", "--ignore-user-config",
               "--ignore-rules", "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
               "--color", "never", "--json", "--model", MODEL, "-C", temp,
               "-c", 'web_search="disabled"', "-c", "project_doc_max_bytes=0",
               "-c", "skills.include_instructions=false", "-c", "agents.enabled=false",
               "-c", 'model_reasoning_effort="medium"', "-c", "mcp_servers={}"]
        for name in DISABLED:
            cmd.extend(["--disable", name])
        if schema:
            path = Path(temp) / "schema.json"
            path.write_text(json.dumps(schema))
            cmd.extend(["--output-schema", str(path)])
        cmd.append("-")
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("CODEX_THREAD", "CODEX_TURN", "CODEX_PARENT"))}
        result = subprocess.run(cmd, input=prompt, text=True, capture_output=True, cwd=temp,
                                env=env, timeout=timeout)
        content = usage = None
        for line in result.stdout.splitlines():
            event = json.loads(line)
            item = event.get("item", {})
            if event["type"] in {"turn.failed", "error"}:
                detail = event.get("error", event.get("message", "Codex failed"))
                raise RuntimeError(str(detail)[:1000])
            if item.get("type") == "error" and item.get("message","").startswith("Code Mode is unavailable because code-mode host is disabled."):
                continue
            if item.get("type") not in {None, "agent_message", "reasoning"}:
                raise RuntimeError("Host-side tool activity during model-only inference")
            if event["type"] == "item.completed" and item.get("type") == "agent_message":
                content = item["text"]
            if event["type"] == "turn.completed":
                usage = event["usage"]
        if result.returncode or not content or usage is None:
            raise RuntimeError(f"Codex exited {result.returncode} without a completed answer")
        return content, usage


class CliConnection(Connection):
    def __call__(self, stage, prompt):
        print(f"Codex CLI: {stage}", flush=True)
        schema = (self._response_format or {}).get("json_schema", {}).get("schema")
        try:
            text, usage = infer(self._instructions + "\n" + prompt, schema, self._timeout)
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            self.failures.append(dict(stage=stage, transport="codex-exec", reason=str(e)[:1000]))
            raise RuntimeError(f"Codex CLI {stage}: {e}") from None
        self.usage.append(dict(stage=stage, transport="codex-exec", modelId=MODEL,
                               prompt_tokens=usage["input_tokens"], completion_tokens=usage["output_tokens"]))
        return text
