"""Run the pinned CS239 application port with inference from a signed-in Codex CLI."""
import argparse
from pathlib import Path
from unittest.mock import patch

from policyweave.adapters import compatible
from policyweave.policy_adder import codex, student

from codex_coding_transport import CliProxy
from codex_transport import CliConnection, MODEL


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Clean original app checkout")
    parser.add_argument("--output", type=Path, required=True, help="New sibling output directory")
    parser.add_argument("--work-dir", type=Path, required=True, help="New private scratch directory")
    parser.add_argument("--container-codex", type=Path, required=True,
                        help="Native codex binary with the matching codex-code-mode-host alongside it")
    parser.add_argument("--image", default="dragonparty-policyweave:phase2")
    args = parser.parse_args()
    binary = args.container_codex.resolve(strict=True)
    if binary.name != "codex" or not (binary.parent / "codex-code-mode-host").is_file():
        parser.error("Select the native codex binary in its installed bundle with codex-code-mode-host.")
    # The course settings schema requires a URL. Both inference transports below
    # use the signed-in CLI, and the reserved .invalid domain cannot receive calls.
    settings = dict(modelId=MODEL, reasoningEffort="medium", baseUrl="https://unused.invalid",
                    protocol="chat-completions", timeoutSeconds=1800)
    with patch.object(compatible, "Connection", CliConnection), patch.object(codex, "ModelProxy", CliProxy):
        result = student.run(args.input, args.output, settings, work=args.work_dir,
                             image=args.image, codex=str(binary), repairs=3,
                             progress=lambda stage: print(stage, flush=True))
    print(result)


if __name__ == "__main__":
    main()
