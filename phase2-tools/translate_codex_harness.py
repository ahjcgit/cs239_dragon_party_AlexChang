"""Run PolicyWeave's translate-harness command with the signed-in Codex CLI."""
import argparse
from pathlib import Path

from policyweave.workbench.translate_harness import INSTRUCTIONS, translate

from codex_transport import CliConnection, MODEL


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--original-app", type=Path, required=True)
    parser.add_argument("--ported-app", type=Path, required=True)
    args = parser.parse_args()
    settings = dict(modelId=MODEL, reasoningEffort="medium", protocol="chat-completions",
                    baseUrl="https://unused.invalid", timeoutSeconds=1200)
    report = translate(args.input, args.output, original_app=args.original_app,
                       ported_app=args.ported_app, generate=CliConnection(settings, instructions=INSTRUCTIONS))
    print(f"Translated {len(report['cases'])} scenarios to {args.output}")
    for limitation in report["limitations"]:
        print(limitation)
