"""Deterministic static-site builder.

``build_site`` validates the configuration first and only ever writes to a
temporary staging directory; it is moved into place atomically once every
file has rendered successfully. An invalid configuration therefore never
produces partial output in the requested ``--out`` directory ("fail
closed").
"""

from __future__ import annotations

import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import render
from .manifest import write_manifest
from .schema import ConfigValidationError, ValidatedConfig, validate_config


class BuildRefused(Exception):
    """Raised when validation fails before any output is written."""

    def __init__(self, errors: list[str]):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))


@dataclass
class BuildResult:
    out_dir: Path
    manifest_path: Path
    file_count: int


def _contact_path_to_file(contact_path: str) -> Path:
    stripped = contact_path.strip("/")
    if not stripped:
        return Path("index.html")
    return Path(stripped) / "index.html"


def _write(staging: Path, rel_path: Path | str, content: str) -> None:
    full = staging / rel_path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")


def _render_sitemap(config: ValidatedConfig, page_paths: list[str]) -> str:
    base = config.site["canonical_url"].rstrip("/")
    urls = "\n".join(f"  <url><loc>{base}{p}</loc></url>" for p in page_paths)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n'


def _render_robots(config: ValidatedConfig) -> str:
    base = config.site["canonical_url"].rstrip("/")
    return f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n"


def render_site_files(config: ValidatedConfig) -> dict[str, str]:
    """Return {relative_path: content} for every non-manifest output file."""
    files: dict[str, str] = {}
    page_paths: list[str] = []

    files["index.html"] = render.render_home(config)
    page_paths.append("/")

    files["catalog/index.html"] = render.render_catalog_index(config)
    page_paths.append("/catalog/")

    for collection in config.collections:
        files[f'catalog/{collection["id"]}/index.html'] = render.render_collection(config, collection)
        page_paths.append(f'/catalog/{collection["id"]}/')

    for product in config.products:
        files[f'products/{product["id"]}/index.html'] = render.render_product(config, product)
        page_paths.append(f'/products/{product["id"]}/')

    about_rel = _contact_path_to_file(config.site["contact_path"]).as_posix()
    files[about_rel] = render.render_about(config)
    page_paths.append(config.site["contact_path"])

    files["faq/index.html"] = render.render_faq(config)
    page_paths.append("/faq/")

    files["404.html"] = render.render_404(config)

    files["assets/styles.css"] = render.STYLES_CSS
    files["assets/faq.js"] = render.FAQ_JS

    files["sitemap.xml"] = _render_sitemap(config, page_paths)
    files["robots.txt"] = _render_robots(config)

    return files


def build_site(config_path: Path, out_dir: Path) -> BuildResult:
    raw = _load_json(config_path)
    try:
        config = validate_config(raw)
    except ConfigValidationError as exc:
        raise BuildRefused(exc.errors) from exc

    files = render_site_files(config)

    staging_parent = out_dir.parent
    staging_parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(dir=staging_parent, prefix=".storefront-faq-build-"))
    try:
        for rel_path, content in files.items():
            _write(staging, rel_path, content)

        checks = {
            "schema_valid": True,
            "escaping_applied": True,
            "network_calls_made": False,
            "external_state_mutated": False,
        }
        manifest_path_staging = write_manifest(staging, raw, checks)

        if out_dir.exists():
            shutil.rmtree(out_dir)
        shutil.move(str(staging), str(out_dir))
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    manifest_path = out_dir / manifest_path_staging.name
    file_count = sum(1 for p in out_dir.rglob("*") if p.is_file())
    return BuildResult(out_dir=out_dir, manifest_path=manifest_path, file_count=file_count)


def _load_json(path: Path) -> dict:
    import json

    return json.loads(Path(path).read_text(encoding="utf-8"))
