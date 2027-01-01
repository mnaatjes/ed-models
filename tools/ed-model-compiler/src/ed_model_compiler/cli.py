"""CLI entrypoint for ed-model-compiler (RFC 0031 & ENF-SDD-08 compliant)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ed_model_compiler import __version__
from ed_model_compiler.gate import GateValidationError, load_and_validate
from ed_model_compiler.synthesizer import check_artifacts, plan_artifacts, write_artifacts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ed-model-compile")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd in ("build", "check", "status"):
        p = sub.add_parser(cmd)
        p.add_argument("--json", action="store_true", dest="as_json")

    args = parser.parse_args(argv)
    root = Path.cwd()

    try:
        inputs = load_and_validate(root)
    except GateValidationError as exc:
        if args.as_json:
            print(json.dumps({"status": "error", "error": str(exc)}))
        else:
            print(f"[GATE FAIL] {exc}", file=sys.stderr)
        return 1

    artifacts = plan_artifacts(inputs)

    if args.command == "build":
        written = write_artifacts(root, artifacts)
        if args.as_json:
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "models": len(inputs.models),
                        "files": len(written),
                    }
                )
            )
        else:
            print(
                f"[BUILD PASS] sources={len(inputs.enabled_sources)} "
                f"models={len(inputs.models)} files={len(written)}"
            )
        return 0

    if args.command == "check":
        drifts = check_artifacts(root, artifacts)
        if drifts:
            if args.as_json:
                print(json.dumps({"status": "drift", "drifts": drifts}))
            else:
                print(f"[CHECK FAIL] {len(drifts)} drift(s): {', '.join(drifts)}", file=sys.stderr)
            return 1
        if args.as_json:
            print(
                json.dumps({"status": "ok", "models": len(inputs.models), "files": len(artifacts)})
            )
        else:
            print(
                f"[CHECK PASS] ed-model-compiler in sync "
                f"(models={len(inputs.models)}, files={len(artifacts)})"
            )
        return 0

    drifts = check_artifacts(root, artifacts)
    payload = {
        "tool": "ed-model-compile",
        "version": __version__,
        "enabled_sources": inputs.enabled_sources,
        "disabled_sources": inputs.disabled_sources,
        "models": len(inputs.models),
        "in_sync": not drifts,
    }
    if args.as_json:
        print(json.dumps(payload))
    else:
        print(
            f"[STATUS] ed-model-compile v{__version__} "
            f"sources={len(inputs.enabled_sources)} models={len(inputs.models)} "
            f"in_sync={not drifts}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
