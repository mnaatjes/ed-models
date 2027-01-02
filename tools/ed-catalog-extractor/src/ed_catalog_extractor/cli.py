"""CLI entrypoint for ed-catalog-extractor (RFC 0031 compliant)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ed_catalog_extractor import __version__
from ed_catalog_extractor.extractor import run_build
from ed_catalog_extractor.localisation import run_localisation_build


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ed-catalog-extract")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Extract static catalogs into data/derived IR JSON.")
    p_build.add_argument("--source", default="all")
    p_build.add_argument("--json", action="store_true", dest="as_json")

    p_status = sub.add_parser("status", help="Show extractor status.")
    p_status.add_argument("--json", action="store_true", dest="as_json")

    args = parser.parse_args(argv)
    root = Path.cwd()

    if args.command == "status":
        ir_path = root / "data" / "derived" / "catalogs" / "models.json"
        loc_ir = root / "data" / "derived" / "catalogs" / "localisation.json"
        payload = {
            "tool": "ed-catalog-extract",
            "version": __version__,
            "ir_exists": ir_path.is_file(),
            "localisation_ir_exists": loc_ir.is_file(),
        }
        if args.as_json:
            print(json.dumps(payload))
        else:
            print(
                f"[STATUS] ed-catalog-extract v{__version__} "
                f"ir_exists={ir_path.is_file()} localisation_ir_exists={loc_ir.is_file()}"
            )
        return 0

    outputs: list[Path] = []
    if args.source in ("all", "catalogs"):
        outputs.append(run_build(root, "catalogs"))
    if args.source in ("all", "localisation"):
        outputs.append(run_localisation_build(root))
    if not outputs:
        outputs.append(run_build(root, args.source))

    rels = [str(p.relative_to(root)) for p in outputs]
    if args.as_json:
        print(json.dumps({"status": "ok", "output_irs": rels}))
    else:
        print(f"[EXTRACT PASS] wrote {', '.join(rels)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
