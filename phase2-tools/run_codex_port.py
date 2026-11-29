"""Run the pinned CS239 application port with inference from a signed-in Codex CLI."""
import argparse
from pathlib import Path
from unittest.mock import patch

from policyweave.adapters import compatible
from policyweave.policy_adder import codex, student

from codex_coding_transport import CliProxy
from codex_transport import CliConnection, MODEL


AGENT_SCOPE = """This Dragon Party policy applies to calls by the Knight, Wizard,
Rogue and DM. The engine is the trusted host. Human presenter, spectator and
audit endpoints remain under the original application's authorization. Do not
install an additional gate on them or add them to the agent call contract.
Use one consistent character identifier for request principals, potion stock
and target HP within each engine's policy instance. Preserve normal permitted
actions, including a stocked Rogue using a potion on a living hero. Verify this
positive case and retain the original game's presenter and roll-audit behavior.
Keep newly generated implementation and report files under policy_port/."""


class AgentScopeConnection(CliConnection):
    def __call__(self, stage, prompt):
        if stage in {"inventory", "binding-plan"}:
            prompt = AGENT_SCOPE + "\n\n" + prompt
        return super().__call__(stage, prompt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Clean original app checkout")
    parser.add_argument("--output", type=Path, required=True, help="New sibling output directory")
    parser.add_argument("--work-dir", type=Path, required=True, help="New private scratch directory")
    parser.add_argument("--container-codex", type=Path, required=True,
                        help="Native codex binary with the matching codex-code-mode-host alongside it")
    parser.add_argument("--image", default="dragonparty-policyweave:phase2")
    parser.add_argument("--agent-scope", action="store_true",
                        help="Translate the agent policies while preserving human-facing game behavior")
    args = parser.parse_args()
    binary = args.container_codex.resolve(strict=True)
    if binary.name != "codex" or not (binary.parent / "codex-code-mode-host").is_file():
        parser.error("Select the native codex binary in its installed bundle with codex-code-mode-host.")
    # The course settings schema requires a URL. Both inference transports below
    # use the signed-in CLI, and the reserved .invalid domain cannot receive calls.
    settings = dict(modelId=MODEL, reasoningEffort="medium", baseUrl="https://unused.invalid",
                    protocol="chat-completions", timeoutSeconds=1800)
    session = codex.CodexPort.session

    def scoped_session(port, workspace, prompt, name, readonly=(), *, writable=()):
        if args.agent_scope and name.startswith(("rules-", "instrument-")):
            prompt = AGENT_SCOPE + "\n\n" + prompt
        return session(port, workspace, prompt, name, readonly, writable=writable)

    connection = AgentScopeConnection if args.agent_scope else CliConnection
    with (patch.object(compatible, "Connection", connection), patch.object(codex, "ModelProxy", CliProxy),
          patch.object(codex.CodexPort, "session", scoped_session)):
        result = student.run(args.input, args.output, settings, work=args.work_dir,
                             image=args.image, codex=str(binary), repairs=3,
                             progress=lambda stage: print(stage, flush=True))
    print(result)


if __name__ == "__main__":
    main()
