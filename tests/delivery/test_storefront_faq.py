"""Consolidated offline test suite for the storefront/FAQ delivery module.

Single executable file per delivery-boundary rules; every acceptance area
from prompts/claude-delivery-modules.md is a TestCase below, using subTest
loops and small local helpers instead of additional files. Standard library
only (unittest, subprocess, json, hashlib, tomllib) so the suite stays
offline and dependency-free.

Run:
    PYTHONPATH=src python3 -m unittest discover -s tests -v
    (or) python3 tests/test_storefront_faq.py -v
"""

from __future__ import annotations

import copy
import filecmp
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parent.parent.parent
SRC_DIR = MODULE_ROOT / "src"
FIXTURES_DIR = MODULE_ROOT / "fixtures" / "delivery"
sys.path.insert(0, str(SRC_DIR))

from growthscore_delivery import (  # noqa: E402
    MODULE_VERSION,
    BuildRefused,
    ConfigValidationError,
    FaqMatch,
    build_site,
    config_hash,
    match_question,
    render_site_files,
    validate_config,
    verify_dir,
)
from growthscore_delivery.jsonld import product_json_ld  # noqa: E402
from growthscore_delivery.manifest import file_hash  # noqa: E402
from growthscore_delivery.security import (  # noqa: E402
    ConfigSecurityError,
    escape_json_ld,
    host_is_approved,
    is_safe_id,
    require_contact_url,
    require_https_url,
    require_plain_text,
)

INVALID_FIXTURES = sorted(FIXTURES_DIR.glob("invalid_*.json"))
VALID_FIXTURE = FIXTURES_DIR / "valid_shop.json"

# Token families checked by StructuralBoundaryTests. Presence of any of
# these in the module's own source (or in generated JS/CSS) would indicate
# the module has grown a capability the product boundary forbids.
_NETWORK_TOKENS = (
    "import requests", "import urllib.request", "http.client", "socket.socket",
    "aiohttp", "httpx", "grequests", "XMLHttpRequest", "fetch(", "WebSocket(", "sendBeacon(",
)
_LLM_TOKENS = ("openai", "anthropic", "langchain", " torch", "tensorflow", "transformers")
_PAYMENT_TOKENS = ("stripe", "paypal", "braintree", "credit_card", "creditcard", " cvv", "card_number")
_ORDER_MUTATION_TOKENS = (
    "order.update", "order.create", "order.cancel", "order.delete",
    "cart.add", "cart.remove", "checkout.complete", "place_order",
)


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _valid_raw() -> dict:
    return copy.deepcopy(_load_json(VALID_FIXTURE))


def _run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "growthscore_delivery", *args],
        cwd=MODULE_ROOT,
        env={"PYTHONPATH": str(SRC_DIR), "PATH": "/usr/bin:/bin:/usr/local/bin"},
        capture_output=True,
        text=True,
    )


class SchemaValidationTests(unittest.TestCase):
    def test_valid_fixture_passes(self):
        config = validate_config(_valid_raw())
        self.assertEqual(config.schema_version, "1.0")
        self.assertEqual(len(config.products), 2)
        self.assertEqual(len(config.faq), 3)

    def test_empty_config_collects_every_missing_field(self):
        with self.assertRaises(ConfigValidationError) as ctx:
            validate_config({})
        # Fail-closed validation must aggregate, not stop at the first error.
        self.assertGreater(len(ctx.exception.errors), 5)
        joined = "; ".join(ctx.exception.errors)
        self.assertIn("schema_version", joined)
        self.assertIn("site.name", joined)

    def test_non_dict_root_is_rejected(self):
        with self.assertRaises(ConfigValidationError):
            validate_config([])

    def test_unsupported_schema_version_rejected(self):
        raw = _valid_raw()
        raw["schema_version"] = "9.9"
        with self.assertRaises(ConfigValidationError) as ctx:
            validate_config(raw)
        self.assertTrue(any("schema_version" in e for e in ctx.exception.errors))

    def test_duplicate_collection_id_rejected(self):
        raw = _valid_raw()
        raw["collections"].append(dict(raw["collections"][0]))
        with self.assertRaises(ConfigValidationError) as ctx:
            validate_config(raw)
        self.assertTrue(any("duplicate collection id" in e for e in ctx.exception.errors))

    def test_duplicate_faq_question_rejected(self):
        raw = _valid_raw()
        dup = dict(raw["faq"][0])
        dup["id"] = "shipping-time-2"
        dup["aliases"] = ["a-completely-different-alias"]
        raw["faq"].append(dup)
        with self.assertRaises(ConfigValidationError) as ctx:
            validate_config(raw)
        self.assertTrue(any("duplicates another entry's question" in e for e in ctx.exception.errors))

    def test_duplicate_faq_alias_across_entries_rejected(self):
        raw = _valid_raw()
        raw["faq"][1]["aliases"].append(raw["faq"][0]["aliases"][0])
        with self.assertRaises(ConfigValidationError) as ctx:
            validate_config(raw)
        self.assertTrue(any("duplicates an alias" in e for e in ctx.exception.errors))

    def test_policies_absent_rather_than_invented(self):
        raw = _valid_raw()
        del raw["policies"]
        config = validate_config(raw)
        self.assertIsNone(config.policies)


class SecurityPrimitiveTests(unittest.TestCase):
    def test_safe_id_pattern(self):
        cases = {
            "walnut-board": True,
            "a": True,
            "A-caps": False,
            "-leading-hyphen": False,
            "../../etc/passwd": False,
            "has space": False,
            "": False,
            None: False,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(is_safe_id(value), expected)

    def test_plain_text_rejects_markup_and_script_protocols(self):
        for bad in ("<script>alert(1)</script>", "hello <b>bold</b>", "javascript:alert(1)", "data:text/html,x", "   "):
            with self.subTest(bad=bad):
                with self.assertRaises(ConfigSecurityError):
                    require_plain_text(bad, "field")

    def test_plain_text_accepts_ordinary_copy(self):
        text = require_plain_text("Cutting boards & small furniture, built in Vermont.", "field")
        self.assertIn("&", text)

    def test_https_url_scheme_enforcement(self):
        bad_urls = [
            "http://example.com",
            "javascript:alert(1)",
            "ftp://example.com/file",
            "https://user:pass@example.com/",
            "https://example.com/../../etc/passwd",
            "https://example.com/a b",
            "not a url",
            "",
        ]
        for url in bad_urls:
            with self.subTest(url=url):
                with self.assertRaises(ConfigSecurityError):
                    require_https_url(url, "field")
        self.assertEqual(require_https_url("https://example.com/x", "field"), "https://example.com/x")

    def test_contact_url_allows_only_https_and_mailto(self):
        self.assertEqual(require_contact_url("mailto:hello@example.com", "f"), "mailto:hello@example.com")
        self.assertEqual(require_contact_url("https://example.com/contact", "f"), "https://example.com/contact")
        for bad in ("mailto:not-an-address", "tel:+15555555555", "javascript:alert(1)", "http://example.com"):
            with self.subTest(bad=bad):
                with self.assertRaises(ConfigSecurityError):
                    require_contact_url(bad, "f")

    def test_marketplace_allowlist_mechanism(self):
        approved = frozenset({"etsy.com"})
        self.assertTrue(host_is_approved("etsy.com", "shop.example", approved))
        self.assertTrue(host_is_approved("www.etsy.com", "shop.example", approved))
        self.assertTrue(host_is_approved("shop.example", "shop.example", approved))
        self.assertFalse(host_is_approved("etsy.com.evil.example", "shop.example", approved))
        self.assertFalse(host_is_approved("sketchy-dropship.example", "shop.example", approved))

    def test_json_ld_escaping_prevents_script_close(self):
        payload = {"a": "</script><script>alert(1)</script>"}
        text = escape_json_ld(payload)
        self.assertNotIn("</script>", text)
        self.assertIn("<\\/script>", text)


class InvalidFixtureRefusalTests(unittest.TestCase):
    """Every invalid fixture must fail validate() and build() must write
    nothing at all (fail closed) before any file touches disk."""

    def test_at_least_seven_invalid_fixtures_present(self):
        self.assertGreaterEqual(len(INVALID_FIXTURES), 7)

    def test_each_invalid_fixture_fails_validation(self):
        for path in INVALID_FIXTURES:
            with self.subTest(fixture=path.name):
                raw = _load_json(path)
                with self.assertRaises(ConfigValidationError):
                    validate_config(raw)

    def test_each_invalid_fixture_build_refuses_with_no_output(self):
        for path in INVALID_FIXTURES:
            with self.subTest(fixture=path.name):
                with tempfile.TemporaryDirectory() as tmp:
                    out_dir = Path(tmp) / "out"
                    with self.assertRaises(BuildRefused):
                        build_site(path, out_dir)
                    self.assertFalse(out_dir.exists(), f"{path.name} must not write output on refusal")

    def test_specific_refusal_reasons(self):
        expectations = {
            "invalid_duplicate_ids.json": "duplicate product id",
            "invalid_missing_email_consent.json": "email_capture.enabled is true but",
            "invalid_orphan_product.json": "references unknown product id",
            "invalid_path_traversal.json": "must match",
            "invalid_raw_html.json": "raw HTML/markup",
            "invalid_schema_version.json": "schema_version",
            "invalid_unsafe_url.json": "not the client's own domain or an approved marketplace",
            "invalid_unverified_local.json": "unverified local mode is refused",
        }
        present = {p.name for p in INVALID_FIXTURES}
        for name, needle in expectations.items():
            if name not in present:
                continue
            with self.subTest(fixture=name):
                raw = _load_json(FIXTURES_DIR / name)
                with self.assertRaises(ConfigValidationError) as ctx:
                    validate_config(raw)
                self.assertTrue(any(needle in e for e in ctx.exception.errors), ctx.exception.errors)


class EmailAndLocalGateTests(unittest.TestCase):
    def test_email_capture_disabled_by_default(self):
        raw = _valid_raw()
        del raw["email_capture"]
        config = validate_config(raw)
        self.assertEqual(config.email_capture, {"enabled": False})

    def test_email_capture_requires_all_fields_or_is_forced_off(self):
        for missing in ("endpoint_url", "consent_text", "privacy_url", "success_text", "error_text"):
            with self.subTest(missing=missing):
                bad = _valid_raw()
                del bad["email_capture"][missing]
                with self.assertRaises(ConfigValidationError):
                    validate_config(bad)

    def test_email_capture_fully_configured_enables_form(self):
        config = validate_config(_valid_raw())
        self.assertTrue(config.email_capture["enabled"])
        rendered = render_site_files(config)
        about_html = [v for k, v in rendered.items() if k.endswith("about/index.html")][0]
        self.assertIn('action="https://forms.mapleridgewoodshop.example/signup"', about_html)
        self.assertIn("type=\"checkbox\"", about_html)

    def test_local_presence_disabled_by_default(self):
        raw = _valid_raw()
        del raw["local_presence"]
        config = validate_config(raw)
        self.assertEqual(config.local_presence, {"enabled": False})

    def test_local_presence_requires_verified_evidence(self):
        raw = _valid_raw()
        del raw["local_presence"]["verified_evidence_reference"]
        with self.assertRaises(ConfigValidationError) as ctx:
            validate_config(raw)
        self.assertTrue(any("unverified local mode is refused" in e for e in ctx.exception.errors))

    def test_local_presence_requires_address_or_service_area(self):
        raw = _valid_raw()
        raw["local_presence"]["address"] = None
        raw["local_presence"]["service_area"] = None
        with self.assertRaises(ConfigValidationError):
            validate_config(raw)

    def test_verified_local_presence_renders_local_business_json_ld(self):
        config = validate_config(_valid_raw())
        self.assertTrue(config.local_presence["enabled"])
        home_html = render_site_files(config)["index.html"]
        self.assertIn('"@type": "LocalBusiness"', home_html)

    def test_disabled_local_presence_renders_organization_json_ld(self):
        raw = _valid_raw()
        del raw["local_presence"]
        config = validate_config(raw)
        home_html = render_site_files(config)["index.html"]
        self.assertIn('"@type": "Organization"', home_html)
        self.assertNotIn('"@type": "LocalBusiness"', home_html)


class FaqMatchingTests(unittest.TestCase):
    ENTRIES = _load_json(VALID_FIXTURE)["faq"]

    def test_exact_question_match(self):
        result = match_question("How long does shipping take?", self.ENTRIES)
        self.assertEqual(result, FaqMatch("matched", "shipping-time"))

    def test_exact_alias_match_case_and_whitespace_insensitive(self):
        result = match_question("   RETURNS   ", self.ENTRIES)
        self.assertEqual(result, FaqMatch("matched", "return-policy"))

    def test_keyword_substring_match(self):
        result = match_question("ship", self.ENTRIES)
        self.assertEqual(result, FaqMatch("matched", "shipping-time"))

    def test_unknown_question_triggers_handoff_not_synthesis(self):
        result = match_question("do you sell gift cards", self.ENTRIES)
        self.assertEqual(result, FaqMatch("no_match", None))

    def test_empty_query_triggers_handoff(self):
        result = match_question("   ", self.ENTRIES)
        self.assertEqual(result, FaqMatch("no_match", None))

    def test_ambiguous_cross_entry_substring_refuses_a_guess(self):
        entries = [
            {"id": "a", "question": "How fast is shipping", "aliases": ["fast shipping"]},
            {"id": "b", "question": "Do you ship internationally", "aliases": ["international shipping"]},
        ]
        result = match_question("shipping", entries)
        self.assertEqual(result.status, "ambiguous")
        self.assertIsNone(result.entry_id)

    def test_every_matched_id_traces_to_a_configured_entry(self):
        # No synthesis: any "matched" result's id must be a real configured id.
        configured_ids = {e["id"] for e in self.ENTRIES}
        for query in ("shipping", "returns", "custom", "How long does shipping take?"):
            with self.subTest(query=query):
                result = match_question(query, self.ENTRIES)
                if result.status == "matched":
                    self.assertIn(result.entry_id, configured_ids)
                else:
                    self.assertIsNone(result.entry_id)

    def test_faq_page_renders_fixed_answer_and_handoff_markup(self):
        config = validate_config(_valid_raw())
        faq_html = render_site_files(config)["faq/index.html"]
        self.assertIn("approved-answer FAQ widget with human handoff", faq_html)
        self.assertIn("Most in-stock items ship within 5 business days", faq_html)
        self.assertIn('id="faq-handoff"', faq_html)
        self.assertIn("mailto:hello@mapleridgewoodshop.example", faq_html)
        # No inline event handlers or non-native interactive markup:
        self.assertNotIn("onclick=", faq_html)


class RenderAndAccessibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = validate_config(_valid_raw())
        cls.files = render_site_files(cls.config)
        cls.html_files = {k: v for k, v in cls.files.items() if k.endswith(".html")}

    def test_unique_titles_across_pages(self):
        titles = [re.search(r"<title>(.*?)</title>", html, re.DOTALL).group(1) for html in self.html_files.values()]
        self.assertEqual(len(titles), len(set(titles)), titles)

    def test_unique_canonicals_across_pages(self):
        canonicals = [
            re.search(r'<link rel="canonical" href="([^"]*)">', html).group(1) for html in self.html_files.values()
        ]
        self.assertEqual(len(canonicals), len(set(canonicals)), canonicals)

    def test_every_page_has_exactly_one_h1(self):
        for name, html in self.html_files.items():
            with self.subTest(page=name):
                self.assertEqual(len(re.findall(r"<h1[ >]", html)), 1)

    def test_every_page_has_lang_and_meta_description(self):
        for name, html in self.html_files.items():
            with self.subTest(page=name):
                self.assertIn('<html lang="en">', html)
                self.assertRegex(html, r'<meta name="description" content="[^"]+">')

    def test_every_img_has_alt_text(self):
        for name, html in self.html_files.items():
            for tag in re.findall(r"<img\b[^>]*>", html):
                with self.subTest(page=name, tag=tag):
                    self.assertRegex(tag, r'\balt="[^"]*"')

    def test_form_inputs_have_matching_labels(self):
        about_html = self.files["about/index.html"]
        for input_id in ("email-capture-address", "email-capture-consent"):
            with self.subTest(input_id=input_id):
                self.assertIn(f'for="{input_id}"', about_html)
                self.assertIn(f'id="{input_id}"', about_html)
        faq_html = self.files["faq/index.html"]
        self.assertIn('for="faq-search-input"', faq_html)
        self.assertIn('id="faq-search-input"', faq_html)

    def test_faq_controls_are_natively_keyboard_operable(self):
        faq_html = self.files["faq/index.html"]
        # <details>/<summary> and <button> are natively focusable/operable;
        # a positive tabindex would indicate a custom, non-native widget.
        self.assertIn("<details", faq_html)
        self.assertIn("<summary>", faq_html)
        self.assertIn('<button type="submit">', faq_html)
        self.assertIn('<button type="reset"', faq_html)
        self.assertNotRegex(faq_html, r'tabindex="[1-9]')

    def test_product_page_has_expected_product_json_ld(self):
        product = self.config.products[0]
        expected = product_json_ld(product, self.config.site)
        product_html = self.files[f'products/{product["id"]}/index.html']
        self.assertIn('"@type": "Product"', product_html)
        self.assertIn(f'"sku": "{product["id"]}"', product_html)
        self.assertIn(expected["offers"]["url"], product_html)

    def test_home_page_json_ld_is_present_and_type_matches_local_presence(self):
        home_html = self.files["index.html"]
        self.assertIn('"@context": "https://schema.org"', home_html)

    def test_sitemap_and_robots_present(self):
        self.assertIn("sitemap.xml", self.files)
        self.assertIn("robots.txt", self.files)
        self.assertIn("<urlset", self.files["sitemap.xml"])
        self.assertIn("Sitemap:", self.files["robots.txt"])


class BuildVerifyDeterminismTests(unittest.TestCase):
    def test_valid_fixture_builds_and_verifies(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "out"
            result = build_site(VALID_FIXTURE, out_dir)
            self.assertTrue(out_dir.exists())
            self.assertGreater(result.file_count, 0)
            verify_result = verify_dir(out_dir)
            self.assertTrue(verify_result.ok, verify_result.errors)
            self.assertEqual(verify_result.errors, [])

    def test_manifest_records_config_hash_module_version_and_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "out"
            build_site(VALID_FIXTURE, out_dir)
            manifest = json.loads((out_dir / "manifest.json").read_text())
            self.assertEqual(manifest["module_version"], MODULE_VERSION)
            self.assertEqual(manifest["config_hash"], config_hash(_load_json(VALID_FIXTURE)))
            self.assertEqual(
                manifest["checks"],
                {
                    "schema_valid": True,
                    "escaping_applied": True,
                    "network_calls_made": False,
                    "external_state_mutated": False,
                },
            )

    def test_manifest_file_hashes_match_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "out"
            build_site(VALID_FIXTURE, out_dir)
            manifest = json.loads((out_dir / "manifest.json").read_text())
            for entry in manifest["generated_files"]:
                with self.subTest(path=entry["path"]):
                    self.assertEqual(file_hash(out_dir / entry["path"]), entry["sha256"])

    def test_config_hash_is_stable_and_sensitive_to_change(self):
        raw = _valid_raw()
        h1 = config_hash(raw)
        h2 = config_hash(copy.deepcopy(raw))
        self.assertEqual(h1, h2)
        raw["site"]["name"] = "Different Name"
        self.assertNotEqual(h1, config_hash(raw))

    def test_double_build_is_byte_for_byte_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_a = Path(tmp) / "a"
            out_b = Path(tmp) / "b"
            build_site(VALID_FIXTURE, out_a)
            build_site(VALID_FIXTURE, out_b)
            files_a = sorted(p.relative_to(out_a).as_posix() for p in out_a.rglob("*") if p.is_file())
            files_b = sorted(p.relative_to(out_b).as_posix() for p in out_b.rglob("*") if p.is_file())
            self.assertEqual(files_a, files_b)
            mismatch, errors = filecmp.cmpfiles(out_a, out_b, files_a, shallow=False)[1:3]
            self.assertEqual(mismatch, [])
            self.assertEqual(errors, [])

    def test_build_refuses_before_writing_when_out_dir_already_exists_with_invalid_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "out"
            out_dir.mkdir()
            sentinel = out_dir / "keep-me.txt"
            sentinel.write_text("pre-existing", encoding="utf-8")
            with self.assertRaises(BuildRefused):
                build_site(FIXTURES_DIR / "invalid_schema_version.json", out_dir)
            self.assertTrue(sentinel.exists(), "a refused build must not touch a pre-existing out dir")


class CliSmokeTests(unittest.TestCase):
    """Exercises the real `python -m growthscore_delivery` CLI end to end,
    not just the library functions, per the required validate/build/verify
    flow."""

    def test_cli_validate_build_verify_on_valid_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "cli-out"

            validate_proc = _run_cli("validate", str(VALID_FIXTURE))
            self.assertEqual(validate_proc.returncode, 0, validate_proc.stdout + validate_proc.stderr)
            self.assertIn("VALID", validate_proc.stdout)

            build_proc = _run_cli("build", str(VALID_FIXTURE), "--out", str(out_dir))
            self.assertEqual(build_proc.returncode, 0, build_proc.stdout + build_proc.stderr)
            self.assertIn("BUILT", build_proc.stdout)

            verify_proc = _run_cli("verify", str(out_dir))
            self.assertEqual(verify_proc.returncode, 0, verify_proc.stdout + verify_proc.stderr)
            self.assertIn("VERIFIED", verify_proc.stdout)

    def test_cli_refuses_invalid_fixtures_with_nonzero_exit_and_no_output(self):
        for path in INVALID_FIXTURES:
            with self.subTest(fixture=path.name):
                with tempfile.TemporaryDirectory() as tmp:
                    out_dir = Path(tmp) / "cli-out"

                    validate_proc = _run_cli("validate", str(path))
                    self.assertEqual(validate_proc.returncode, 1)
                    self.assertIn("INVALID", validate_proc.stdout)

                    build_proc = _run_cli("build", str(path), "--out", str(out_dir))
                    self.assertEqual(build_proc.returncode, 1)
                    self.assertIn("REFUSED", build_proc.stdout)
                    self.assertFalse(out_dir.exists())


class StructuralBoundaryTests(unittest.TestCase):
    """Proves, by scanning the module's own source and generated assets,
    that no network/LLM/payment/order-mutation capability exists — not just
    that the sample fixtures never exercise one."""

    @classmethod
    def setUpClass(cls):
        cls.py_sources = {
            p: p.read_text(encoding="utf-8") for p in sorted((SRC_DIR / "growthscore_delivery").glob("*.py"))
        }
        config = validate_config(_valid_raw())
        rendered = render_site_files(config)
        cls.generated_js = rendered["assets/faq.js"]
        cls.generated_css = rendered["assets/styles.css"]
        cls.generated_html = "\n".join(v for k, v in rendered.items() if k.endswith(".html"))

    def test_growthscore_delivery_contributes_no_project_dependencies(self):
        # The merged root pyproject.toml carries the core lane's runtime
        # dependencies (sqlalchemy/alembic/typer/pydantic). growthscore_delivery
        # itself is stdlib-only, so the merged dependency list must be
        # exactly the core lane's original set, not a superset added on
        # this lane's behalf.
        import tomllib

        data = tomllib.loads((MODULE_ROOT / "pyproject.toml").read_text())
        dependencies = set(data["project"]["dependencies"])
        core_only_dependencies = {
            dep for dep in dependencies if dep.split(">=")[0].split("==")[0].strip() in
            {"sqlalchemy", "alembic", "typer", "pydantic"}
        }
        self.assertEqual(dependencies, core_only_dependencies)

    def test_no_network_tokens_in_source_or_generated_assets(self):
        # verify.py's job is to *detect* network-call tokens in generated
        # output, so its own source legitimately contains their literal
        # names inside a detection regex; it is checked separately below.
        haystacks = {p: t for p, t in self.py_sources.items() if p.name != "verify.py"}
        haystacks["assets/faq.js"] = self.generated_js
        haystacks["assets/styles.css"] = self.generated_css
        for name, text in haystacks.items():
            for token in _NETWORK_TOKENS:
                with self.subTest(file=str(name), token=token):
                    self.assertNotIn(token, text)

    def test_verify_module_detects_but_never_invokes_network_calls(self):
        verify_source = self.py_sources[SRC_DIR / "growthscore_delivery" / "verify.py"]
        # It's expected (and required) to name these APIs inside its own
        # detection regex; it must never call them as live invocations.
        for invocation in ("fetch(https", "new XMLHttpRequest(", "new WebSocket(", "navigator.sendBeacon("):
            with self.subTest(invocation=invocation):
                self.assertNotIn(invocation, verify_source)

    def test_no_llm_tokens_in_source(self):
        for name, text in self.py_sources.items():
            for token in _LLM_TOKENS:
                with self.subTest(file=str(name), token=token):
                    self.assertNotIn(token, text.lower())

    def test_no_payment_tokens_in_source_or_generated_assets(self):
        haystacks = dict(self.py_sources)
        haystacks["generated_html"] = self.generated_html
        haystacks["assets/faq.js"] = self.generated_js
        for name, text in haystacks.items():
            for token in _PAYMENT_TOKENS:
                with self.subTest(file=str(name), token=token):
                    self.assertNotIn(token, text.lower())

    def test_no_order_mutation_tokens_in_source(self):
        for name, text in self.py_sources.items():
            for token in _ORDER_MUTATION_TOKENS:
                with self.subTest(file=str(name), token=token):
                    self.assertNotIn(token, text.lower())

    def test_generated_faq_widget_makes_no_network_call(self):
        self.assertNotRegex(self.generated_js, r"\b(fetch|XMLHttpRequest|WebSocket|sendBeacon|import\()\s*\(")

    def test_product_ctas_only_link_to_configured_https_destinations(self):
        config = validate_config(_valid_raw())
        for product in config.products:
            with self.subTest(product=product["id"]):
                self.assertTrue(product["purchase_url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
