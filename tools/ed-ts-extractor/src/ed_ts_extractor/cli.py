"""CLI entrypoint for ed-ts-extractor (RFC 0031 compliant)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ed_ts_extractor import __version__
from ed_ts_extractor.parser import run_build


def _repo_root() -> Path:
    return Path.cwd()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ed-ts-extract")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Extract TypeScript models into data/derived IR JSON.")
    p_build.add_argument("--source", default="kayahr_ed_journal")
    p_build.add_argument("--json", action="store_true", dest="as_json")

    p_status = sub.add_parser("status", help="Show extractor status.")
    p_status.add_argument("--json", action="store_true", dest="as_json")

    args = parser.parse_args(argv)
    root = _repo_root()

    if args.command == "status":
        ir_path = root / "data" / "derived" / "ed_journal" / "models.json"
        payload = {"tool": "ed-ts-extract", "version": __version__, "ir_exists": ir_path.is_file()}
        if args.as_json:
            print(json.dumps(payload))
        else:
            print(f"[STATUS] ed-ts-extract v{__version__} ir_exists={ir_path.is_file()}")
        return 0

    out_path = run_build(root, args.source)
    if args.as_json:
        print(json.dumps({"status": "ok", "output_ir": str(out_path.relative_to(root))}))
    else:
        print(f"[EXTRACT PASS] wrote {out_path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
