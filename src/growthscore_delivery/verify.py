"""Post-build verification of a generated static directory.

Re-derives file hashes from disk and checks structural/accessibility
invariants directly against the generated HTML, independent of the builder
that produced it.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .manifest import file_hash

REQUIRED_FILES = ("index.html", "catalog/index.html", "faq/index.html", "404.html", "sitemap.xml", "robots.txt", "manifest.json")

_H1_RE = re.compile(r"<h1[ >]")
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL)
_CANONICAL_RE = re.compile(r'<link rel="canonical" href="([^"]*)">')
_META_DESC_RE = re.compile(r'<meta name="description" content="([^"]*)">')
_LANG_RE = re.compile(r"<html lang=\"[a-z-]+\">")
_IMG_RE = re.compile(r"<img\b[^>]*>")
_IMG_ALT_RE = re.compile(r'\balt="[^"]*"')
_SCRIPT_SRC_RE = re.compile(r'<script[^>]*\bsrc="([^"]*)"')
_NETWORK_CALL_RE = re.compile(r"\b(fetch|XMLHttpRequest|WebSocket|sendBeacon|import\()\s*\(")


@dataclass
class VerifyResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    checked_files: int = 0


def verify_dir(out_dir: Path) -> VerifyResult:
    errors: list[str] = []
    out_dir = Path(out_dir)

    if not out_dir.is_dir():
        return VerifyResult(ok=False, errors=[f"{out_dir} is not a directory"])

    for rel in REQUIRED_FILES:
        if not (out_dir / rel).exists():
            errors.append(f"missing required file {rel}")

    manifest_path = out_dir / "manifest.json"
    checked = 0
    titles: dict[str, str] = {}
    canonicals: dict[str, str] = {}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"manifest.json is not valid JSON: {exc}")
            manifest = None

        if manifest is not None:
            for entry in manifest.get("generated_files", []):
                rel = entry["path"]
                full = out_dir / rel
                if not full.exists():
                    errors.append(f"manifest lists {rel} but it is missing on disk")
                    continue
                actual = file_hash(full)
                if actual != entry["sha256"]:
                    errors.append(f"{rel} does not match the hash recorded in manifest.json")
                checked += 1

    for html_path in sorted(out_dir.rglob("*.html")):
        rel = html_path.relative_to(out_dir).as_posix()
        text = html_path.read_text(encoding="utf-8")

        if not _LANG_RE.search(text):
            errors.append(f"{rel}: missing <html lang=\"...\"> attribute")

        h1_count = len(_H1_RE.findall(text))
        if h1_count != 1:
            errors.append(f"{rel}: expected exactly one <h1>, found {h1_count}")

        title_match = _TITLE_RE.search(text)
        if not title_match or not title_match.group(1).strip():
            errors.append(f"{rel}: missing or empty <title>")
        else:
            titles[rel] = title_match.group(1).strip()

        if not _META_DESC_RE.search(text):
            errors.append(f"{rel}: missing meta description")

        canonical_match = _CANONICAL_RE.search(text)
        if not canonical_match:
            errors.append(f"{rel}: missing canonical link")
        else:
            canonicals[rel] = canonical_match.group(1)

        for img_tag in _IMG_RE.findall(text):
            if not _IMG_ALT_RE.search(img_tag):
                errors.append(f"{rel}: <img> without alt text: {img_tag}")

        for script_src in _SCRIPT_SRC_RE.findall(text):
            if script_src.startswith("http://") or "://" in script_src and "/assets/" not in script_src:
                errors.append(f"{rel}: script src is not a local asset: {script_src}")

        if _NETWORK_CALL_RE.search(text):
            errors.append(f"{rel}: inline network call detected")

    dup_titles = _duplicates(titles)
    if dup_titles:
        errors.append(f"duplicate <title> values across pages: {dup_titles}")
    dup_canonicals = _duplicates(canonicals)
    if dup_canonicals:
        errors.append(f"duplicate canonical URLs across pages: {dup_canonicals}")

    js_path = out_dir / "assets" / "faq.js"
    if js_path.exists():
        js_text = js_path.read_text(encoding="utf-8")
        if _NETWORK_CALL_RE.search(js_text):
            errors.append("assets/faq.js contains a network call, which is not permitted in this lane")

    return VerifyResult(ok=not errors, errors=errors, checked_files=checked)


def _duplicates(mapping: dict[str, str]) -> list[str]:
    seen: dict[str, str] = {}
    dups = []
    for rel, value in mapping.items():
        if value in seen:
            dups.append(f"{value!r} ({seen[value]} vs {rel})")
        else:
            seen[value] = rel
    return dups
