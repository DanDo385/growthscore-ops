"""Build manifest: config hash, module version, generated files, and
verification status. No wall-clock timestamps are recorded so that two
builds of the same config are byte-for-byte identical.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

MODULE_NAME = "storefront-faq"
MODULE_VERSION = "0.1.0"


def config_hash(validated_raw: dict) -> str:
    canonical = json.dumps(validated_raw, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_manifest(out_dir: Path, raw_config: dict, checks: dict) -> dict:
    files = []
    for path in sorted(p for p in out_dir.rglob("*") if p.is_file() and p.name != "manifest.json"):
        rel = path.relative_to(out_dir).as_posix()
        files.append({"path": rel, "sha256": file_hash(path)})

    return {
        "module": MODULE_NAME,
        "module_version": MODULE_VERSION,
        "config_hash": config_hash(raw_config),
        "generated_files": files,
        "checks": checks,
    }


def write_manifest(out_dir: Path, raw_config: dict, checks: dict) -> Path:
    manifest = build_manifest(out_dir, raw_config, checks)
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return manifest_path
