"""CLI entry point: validate / build / verify.

    python -m growthscore_delivery.cli validate <config.json>
    python -m growthscore_delivery.cli build <config.json> --out <dir>
    python -m growthscore_delivery.cli verify <dir>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .build import BuildRefused, build_site
from .schema import ConfigValidationError, validate_config
from .verify import verify_dir


def _cmd_validate(args: argparse.Namespace) -> int:
    raw = json.loads(Path(args.config).read_text(encoding="utf-8"))
    try:
        validate_config(raw)
    except ConfigValidationError as exc:
        print(f"INVALID: {args.config}")
        for message in exc.errors:
            print(f"  - {message}")
        return 1
    print(f"VALID: {args.config}")
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    try:
        result = build_site(Path(args.config), Path(args.out))
    except BuildRefused as exc:
        print(f"REFUSED: {args.config}")
        for message in exc.errors:
            print(f"  - {message}")
        return 1
    print(f"BUILT: {result.out_dir} ({result.file_count} files)")
    print(f"MANIFEST: {result.manifest_path}")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    result = verify_dir(Path(args.dir))
    if result.ok:
        print(f"VERIFIED: {args.dir} ({result.checked_files} files checked against manifest)")
        return 0
    print(f"FAILED: {args.dir}")
    for message in result.errors:
        print(f"  - {message}")
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="growthscore-delivery")
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="Validate a storefront/FAQ configuration file")
    p_validate.add_argument("config")
    p_validate.set_defaults(func=_cmd_validate)

    p_build = sub.add_parser("build", help="Build a static site from a validated configuration")
    p_build.add_argument("config")
    p_build.add_argument("--out", required=True)
    p_build.set_defaults(func=_cmd_build)

    p_verify = sub.add_parser("verify", help="Verify a generated static site directory")
    p_verify.add_argument("dir")
    p_verify.set_defaults(func=_cmd_verify)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
