"""CLI entrypoint for ed-corpus-miner (RFC 0031 compliant)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ed_corpus_miner import __version__
from ed_corpus_miner.readers import run_build


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ed-corpus-mine")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Mine .db or .jsonl corpus into data/derived IR JSON.")
    p_build.add_argument("--source", required=True)
    p_build.add_argument("--json", action="store_true", dest="as_json")

    p_status = sub.add_parser("status", help="Show corpus miner status.")
    p_status.add_argument("--json", action="store_true", dest="as_json")

    args = parser.parse_args(argv)
    root = Path.cwd()

    if args.command == "status":
        payload = {
            "tool": "ed-corpus-mine",
            "version": __version__,
            "supported": ["sqlite", "jsonl"],
        }
        if args.as_json:
            print(json.dumps(payload))
        else:
            print(f"[STATUS] ed-corpus-mine v{__version__} formats=sqlite,jsonl")
        return 0

    out_path = run_build(root, args.source)
    if args.as_json:
        print(json.dumps({"status": "ok", "output_ir": str(out_path.relative_to(root))}))
    else:
        print(f"[MINE PASS] wrote {out_path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
