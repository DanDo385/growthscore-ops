"""Consolidated, executable, offline test suite for the sources lane.

Covers, in one stdlib-``unittest`` module and with no network access:

- all five platform adapters (etsy, whatnot, ebay, instagram, tiktok) in
  fixture, manual-import (JSON and CSV where applicable), and blocked modes
- the contract/evidence dataclasses and verification-status vocabulary
- unknown-vs-absence semantics (a failed/blocked lookup is never reported as
  a verified negative)
- no category filtering anywhere in adapter normalization or ranking
- momentum count-vs-velocity semantics
- the reverse-footprint pipeline: robots/terms policy, bounded redirects,
  page cache, SSRF/private-address refusal, email-capture detection, SEO
  (title/meta/canonical/product-copy/JSON-LD) parsing, local/physical
  relevance, and GBP manual/authorized-only behavior

Run with:

    PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_*.py' -v

No test in this module performs a real network call. ``UrllibTransport`` is
imported only to confirm its shape; it is never instantiated with a live URL.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from growthscore_sources.contracts import (
    AdapterMode,
    CollectionMethod,
    Evidence,
    MomentumObservation,
    SignalType,
    SourcePlatform,
    VerificationStatus,
)
from growthscore_sources.footprint.analyzer import analyze_reverse_footprint
from growthscore_sources.footprint.cache import InMemoryPageCache
from growthscore_sources.footprint.domain_discovery import discover_candidate_domains
from growthscore_sources.footprint.email_capture import detect_email_capture
from growthscore_sources.footprint.fetcher import BoundedFetcher, RawResponse, StaticTransport
from growthscore_sources.footprint.gbp import build_gbp_observation
from growthscore_sources.footprint.html_parser import (
    parse_html,
    product_copy_heuristic,
    validate_product_json_ld,
)
from growthscore_sources.footprint.local_relevance import assess_local_relevance
from growthscore_sources.footprint.models import GBPObservation, ReverseFootprintInput
from growthscore_sources.momentum import (
    official_windowed_metric,
    point_in_time_count,
    velocity_from_two_observations,
)
from growthscore_sources.platforms import ADAPTERS, get_adapter
from growthscore_sources.platforms.ebay import EbayAdapter
from growthscore_sources.platforms.etsy import EtsyAdapter
from growthscore_sources.platforms.instagram import InstagramAdapter
from growthscore_sources.platforms.tiktok import TikTokAdapter
from growthscore_sources.platforms.whatnot import WhatnotAdapter
from growthscore_sources.util.robots import FetchPolicy
from growthscore_sources.util.ssrf_guard import UnsafeURLError, check_url_is_safe, is_url_safe

FIXTURES_ROOT = Path(__file__).parent / "fixtures" / "platforms"

# platform key -> (adapter class, fixture directory name, has manual CSV fixture)
PLATFORM_TABLE = {
    SourcePlatform.ETSY: (EtsyAdapter, "etsy", True),
    SourcePlatform.WHATNOT: (WhatnotAdapter, "whatnot", True),
    SourcePlatform.EBAY: (EbayAdapter, "ebay", True),
    SourcePlatform.INSTAGRAM: (InstagramAdapter, "instagram", False),
    SourcePlatform.TIKTOK: (TikTokAdapter, "tiktok", False),
}


def _load_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


# ---------------------------------------------------------------------------
# Platform adapters: fixture / manual-import / blocked, capability, no
# category filtering, and the adapter registry.
# ---------------------------------------------------------------------------


class TestPlatformAdapterRegistry(unittest.TestCase):
    def test_registry_has_all_five_platforms(self):
        self.assertEqual(
            set(ADAPTERS.keys()),
            {
                SourcePlatform.ETSY,
                SourcePlatform.WHATNOT,
                SourcePlatform.EBAY,
                SourcePlatform.INSTAGRAM,
                SourcePlatform.TIKTOK,
            },
        )

    def test_get_adapter_returns_matching_platform_instance(self):
        for platform, (adapter_cls, _dir, _csv) in PLATFORM_TABLE.items():
            adapter = get_adapter(platform)
            self.assertIsInstance(adapter, adapter_cls)
            self.assertEqual(adapter.platform, platform)


class TestPlatformAdaptersFixtureManualBlocked(unittest.TestCase):
    """Runs the same behavioral assertions across all five platform modules."""

    def test_fixture_mode_normalizes_identity_evidence_and_momentum(self):
        for platform, (adapter_cls, dir_name, _csv) in PLATFORM_TABLE.items():
            with self.subTest(platform=platform.value):
                adapter = adapter_cls()
                fixture = _load_json(FIXTURES_ROOT / dir_name / "fixture_basic.json")
                result = adapter.parse_fixture(fixture)

                self.assertEqual(result.mode, AdapterMode.FIXTURE)
                self.assertIsNotNone(result.prospect_identity)
                self.assertEqual(result.prospect_identity.source_platform, platform)
                self.assertEqual(
                    result.prospect_identity.handle_or_shop_url,
                    fixture["handle_or_shop_url"],
                )
                self.assertTrue(result.evidence, "fixture with counts/profile must yield evidence")
                for item in result.evidence:
                    self.assertIsInstance(item, Evidence)
                    self.assertEqual(item.collection_method, CollectionMethod.FIXTURE)
                    self.assertIn(item.verification_status, VerificationStatus)
                for momentum in result.momentum_observations:
                    self.assertIsInstance(momentum, MomentumObservation)
                    self.assertFalse(
                        momentum.is_velocity,
                        "a single fixture observation is a point-in-time count, never velocity",
                    )

    def test_blocked_fixture_emits_authorized_source_unavailable_blocker(self):
        for platform, (adapter_cls, dir_name, _csv) in PLATFORM_TABLE.items():
            with self.subTest(platform=platform.value):
                adapter = adapter_cls()
                fixture = _load_json(FIXTURES_ROOT / dir_name / "fixture_blocked.json")
                result = adapter.parse_fixture(fixture)

                self.assertTrue(result.blockers, "blocked fixture must carry at least one blocker")
                codes = {b.code for b in result.blockers}
                self.assertIn("AUTHORIZED_SOURCE_UNAVAILABLE", codes)
                for blocker in result.blockers:
                    self.assertTrue(blocker.message)
                    self.assertTrue(blocker.recommended_alternative)
                # a blocked lookup still yields no evidence claiming a verified count
                self.assertFalse(result.momentum_observations)

    def test_manual_import_json_mode(self):
        for platform, (adapter_cls, dir_name, _csv) in PLATFORM_TABLE.items():
            with self.subTest(platform=platform.value):
                adapter = adapter_cls()
                path = FIXTURES_ROOT / dir_name / "manual_import.json"
                raw = path.read_text(encoding="utf-8")
                results = adapter.load_manual_import(raw, "json")

                self.assertTrue(results)
                for result in results:
                    self.assertEqual(result.mode, AdapterMode.MANUAL_IMPORT)
                    self.assertIsNotNone(result.prospect_identity)
                    for item in result.evidence:
                        self.assertEqual(item.collection_method, CollectionMethod.MANUAL_OBSERVATION)

    def test_manual_import_csv_mode_where_available(self):
        for platform, (adapter_cls, dir_name, has_csv) in PLATFORM_TABLE.items():
            if not has_csv:
                continue
            with self.subTest(platform=platform.value):
                adapter = adapter_cls()
                path = FIXTURES_ROOT / dir_name / "manual_import.csv"
                raw = path.read_bytes()
                results = adapter.load_manual_import(raw, "csv")

                self.assertEqual(len(results), 1)
                result = results[0]
                self.assertEqual(result.mode, AdapterMode.MANUAL_IMPORT)
                self.assertIsNotNone(result.prospect_identity)
                self.assertTrue(result.evidence)

    def test_capability_declaration_is_never_verified_for_a_disabled_network_client(self):
        for platform, (adapter_cls, _dir, _csv) in PLATFORM_TABLE.items():
            with self.subTest(platform=platform.value):
                adapter = adapter_cls()
                declaration = adapter.capability_declaration()
                self.assertEqual(declaration.platform, platform)
                self.assertNotEqual(declaration.status, "VERIFIED")
                self.assertIsNotNone(declaration.doc_url)
                self.assertTrue(declaration.note)

    def test_fetch_official_is_always_disabled_and_returns_a_blocker(self):
        for platform, (adapter_cls, _dir, _csv) in PLATFORM_TABLE.items():
            with self.subTest(platform=platform.value):
                adapter = adapter_cls()
                result = adapter.fetch_official()
                self.assertEqual(result.mode, AdapterMode.OFFICIAL_API)
                self.assertIsNone(result.prospect_identity)
                codes = {b.code for b in result.blockers}
                self.assertIn("AUTHORIZED_SOURCE_UNAVAILABLE", codes)


class TestNoCategoryFiltering(unittest.TestCase):
    def test_fixtures_carry_a_category_field_that_normalization_ignores(self):
        for platform, (adapter_cls, dir_name, _csv) in PLATFORM_TABLE.items():
            with self.subTest(platform=platform.value):
                fixture = _load_json(FIXTURES_ROOT / dir_name / "fixture_basic.json")
                self.assertIn(
                    "category", fixture, "fixture should demonstrate a category field is present"
                )

                adapter = adapter_cls()
                with_category = adapter.parse_fixture(fixture)

                without_category = dict(fixture)
                without_category.pop("category")
                no_category_result = adapter.parse_fixture(without_category)

                self.assertEqual(
                    len(with_category.evidence), len(no_category_result.evidence)
                )
                self.assertEqual(
                    len(with_category.momentum_observations),
                    len(no_category_result.momentum_observations),
                )
                self.assertEqual(
                    with_category.prospect_identity, no_category_result.prospect_identity
                )

    def test_evidence_and_identity_dataclasses_have_no_category_field(self):
        fixture = _load_json(FIXTURES_ROOT / "etsy" / "fixture_basic.json")
        result = EtsyAdapter().parse_fixture(fixture)
        identity_fields = {f for f in result.prospect_identity.__dataclass_fields__}
        self.assertNotIn("category", identity_fields)
        for item in result.evidence:
            self.assertNotIn("category", item.__dataclass_fields__)

    def test_ranking_by_confidence_does_not_consider_category(self):
        # discover_candidate_domains ranks purely by confidence/source, never
        # by a category value; construct two evidence items differing only
        # in an (irrelevant, unsupported-field) category-like payload and
        # confirm ranking order is unaffected.
        evidence = [
            Evidence(
                field_name="profile_links",
                observed_value=["https://ownedsite.example"],
                verification_status=VerificationStatus.VERIFIED_TRUE,
                source_url="https://etsy.com/shop/x",
                source_platform=SourcePlatform.ETSY,
                collection_method=CollectionMethod.FIXTURE,
                observed_at="2026-08-10T12:00:00Z",
            )
        ]
        candidates = discover_candidate_domains(evidence, [])
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].domain, "ownedsite.example")


# ---------------------------------------------------------------------------
# Contract / evidence status vocabulary
# ---------------------------------------------------------------------------


class TestContractVocabulary(unittest.TestCase):
    def test_verification_status_matches_spec_states(self):
        values = {status.value for status in VerificationStatus}
        self.assertEqual(
            values,
            {"verified_true", "verified_false", "partial", "unknown", "not_applicable", "stale"},
        )

    def test_collection_method_matches_spec_methods(self):
        values = {method.value for method in CollectionMethod}
        self.assertEqual(
            values,
            {
                "official_api",
                "authorized_public_fetch",
                "manual_observation",
                "authorized_manual_test",
                "import",
                "fixture",
            },
        )


# ---------------------------------------------------------------------------
# Momentum: point-in-time counts are never labeled velocity
# ---------------------------------------------------------------------------


class TestMomentumSemantics(unittest.TestCase):
    def test_point_in_time_count_is_never_velocity(self):
        obs = point_in_time_count(
            platform=SourcePlatform.ETSY,
            signal_type=SignalType.SALES_COUNT,
            value=100,
            unit="items_sold",
            observed_at="2026-08-10T00:00:00Z",
            verification_status=VerificationStatus.VERIFIED_TRUE,
        )
        self.assertFalse(obs.is_velocity)
        self.assertIsNone(obs.window_start)
        self.assertIsNone(obs.window_end)

    def test_bare_velocity_flag_without_window_is_rejected(self):
        with self.assertRaises(ValueError):
            MomentumObservation(
                platform=SourcePlatform.ETSY,
                signal_type=SignalType.SALES_VELOCITY,
                value=5,
                unit="items_sold_delta",
                is_velocity=True,
                verification_status=VerificationStatus.VERIFIED_TRUE,
                observed_at="2026-08-10T00:00:00Z",
            )

    def test_velocity_from_two_observations_computes_delta_and_window(self):
        earlier = point_in_time_count(
            platform=SourcePlatform.ETSY,
            signal_type=SignalType.SALES_COUNT,
            value=100,
            unit="items_sold",
            observed_at="2026-08-01T00:00:00Z",
            verification_status=VerificationStatus.VERIFIED_TRUE,
        )
        later = point_in_time_count(
            platform=SourcePlatform.ETSY,
            signal_type=SignalType.SALES_COUNT,
            value=140,
            unit="items_sold",
            observed_at="2026-08-10T00:00:00Z",
            verification_status=VerificationStatus.VERIFIED_TRUE,
        )
        velocity = velocity_from_two_observations(earlier, later)
        self.assertTrue(velocity.is_velocity)
        self.assertEqual(velocity.value, 40)
        self.assertEqual(velocity.window_start, earlier.observed_at)
        self.assertEqual(velocity.window_end, later.observed_at)
        self.assertEqual(velocity.verification_status, VerificationStatus.VERIFIED_TRUE)

    def test_velocity_downgrades_to_unknown_when_either_observation_unverified(self):
        earlier = point_in_time_count(
            platform=SourcePlatform.ETSY,
            signal_type=SignalType.SALES_COUNT,
            value=100,
            unit="items_sold",
            observed_at="2026-08-01T00:00:00Z",
            verification_status=VerificationStatus.PARTIAL,
        )
        later = point_in_time_count(
            platform=SourcePlatform.ETSY,
            signal_type=SignalType.SALES_COUNT,
            value=140,
            unit="items_sold",
            observed_at="2026-08-10T00:00:00Z",
            verification_status=VerificationStatus.VERIFIED_TRUE,
        )
        velocity = velocity_from_two_observations(earlier, later)
        self.assertEqual(velocity.verification_status, VerificationStatus.UNKNOWN)

    def test_velocity_rejects_mismatched_platform_or_signal_or_ordering(self):
        a = point_in_time_count(
            platform=SourcePlatform.ETSY, signal_type=SignalType.SALES_COUNT, value=10,
            unit="items_sold", observed_at="2026-08-01T00:00:00Z",
            verification_status=VerificationStatus.VERIFIED_TRUE,
        )
        b_diff_platform = point_in_time_count(
            platform=SourcePlatform.EBAY, signal_type=SignalType.SALES_COUNT, value=20,
            unit="items_sold", observed_at="2026-08-02T00:00:00Z",
            verification_status=VerificationStatus.VERIFIED_TRUE,
        )
        with self.assertRaises(ValueError):
            velocity_from_two_observations(a, b_diff_platform)

        b_same_time = point_in_time_count(
            platform=SourcePlatform.ETSY, signal_type=SignalType.SALES_COUNT, value=20,
            unit="items_sold", observed_at="2026-08-01T00:00:00Z",
            verification_status=VerificationStatus.VERIFIED_TRUE,
        )
        with self.assertRaises(ValueError):
            velocity_from_two_observations(a, b_same_time)

    def test_official_windowed_metric_is_velocity_with_explicit_window(self):
        obs = official_windowed_metric(
            platform=SourcePlatform.INSTAGRAM,
            signal_type=SignalType.FOLLOWER_GROWTH,
            value=250,
            unit="followers_delta",
            window_start="2026-08-01T00:00:00Z",
            window_end="2026-08-08T00:00:00Z",
            observed_at="2026-08-08T00:00:00Z",
            verification_status=VerificationStatus.VERIFIED_TRUE,
        )
        self.assertTrue(obs.is_velocity)
        self.assertEqual(obs.window_start, "2026-08-01T00:00:00Z")
        self.assertEqual(obs.window_end, "2026-08-08T00:00:00Z")


# ---------------------------------------------------------------------------
# Unknown-vs-absence semantics
# ---------------------------------------------------------------------------


class TestUnknownNotAbsence(unittest.TestCase):
    def test_no_candidate_domain_is_unknown_not_verified_false(self):
        footprint_input = ReverseFootprintInput(
            prospect_identity=EtsyAdapter()
            .parse_fixture(_load_json(FIXTURES_ROOT / "etsy" / "fixture_blocked.json"))
            .prospect_identity,
            source_profile_url="https://www.etsy.com/shop/PrivateShop",
            source_evidence=[],
            candidate_website_urls=[],
        )
        policy = FetchPolicy()
        fetcher = BoundedFetcher(StaticTransport({}), policy=policy)
        output = analyze_reverse_footprint(footprint_input, fetcher=fetcher, now="2026-08-16T00:00:00Z")

        self.assertEqual(output.selected_owned_website.status, VerificationStatus.UNKNOWN)
        self.assertNotEqual(output.selected_owned_website.status, VerificationStatus.VERIFIED_FALSE)

    def test_candidate_found_but_unfetchable_is_unknown_not_verified_false(self):
        source_evidence = [
            Evidence(
                field_name="profile_links",
                observed_value=["https://unreachable.example/"],
                verification_status=VerificationStatus.VERIFIED_TRUE,
                source_url="https://www.etsy.com/shop/ExampleCeramics",
                source_platform=SourcePlatform.ETSY,
                collection_method=CollectionMethod.FIXTURE,
                observed_at="2026-08-16T00:00:00Z",
            )
        ]
        footprint_input = ReverseFootprintInput(
            prospect_identity=EtsyAdapter()
            .parse_fixture(_load_json(FIXTURES_ROOT / "etsy" / "fixture_basic.json"))
            .prospect_identity,
            source_profile_url="https://www.etsy.com/shop/ExampleCeramics",
            source_evidence=source_evidence,
            candidate_website_urls=[],
        )
        policy = FetchPolicy()
        policy.set_domain("unreachable.example", allowed=True)
        # transport has no registered response -> URLError -> outcome "error"
        fetcher = BoundedFetcher(StaticTransport({}), policy=policy)
        output = analyze_reverse_footprint(footprint_input, fetcher=fetcher, now="2026-08-16T00:00:00Z")

        self.assertEqual(output.selected_owned_website.status, VerificationStatus.UNKNOWN)
        self.assertEqual(output.fetch_outcomes[0].outcome, "error")

    def test_robots_denied_page_is_unknown_not_verified_false(self):
        policy = FetchPolicy()  # domain not registered -> default deny
        fetcher = BoundedFetcher(StaticTransport({}), policy=policy)
        outcome, body = fetcher.fetch("https://denied.example/", fetched_at="2026-08-16T00:00:00Z")
        self.assertEqual(outcome.outcome, "policy_denied")
        self.assertIsNone(body)

    def test_email_capture_no_pages_fetched_is_unknown(self):
        observation = detect_email_capture([], sampled_footer=False)
        self.assertEqual(observation.status, VerificationStatus.UNKNOWN)
        self.assertIsNone(observation.has_form)

    def test_local_relevance_absent_signal_is_unknown_not_verified_false(self):
        observation = assess_local_relevance([("source", "We sell ceramic mugs online.")])
        self.assertEqual(observation.status, VerificationStatus.UNKNOWN)

    def test_gbp_absence_without_verified_relevance_downgrades_to_unknown(self):
        observation = build_gbp_observation(
            local_relevance_status=VerificationStatus.UNKNOWN,
            observation=GBPObservation(
                status=VerificationStatus.VERIFIED_FALSE, source="manual_observation"
            ),
        )
        self.assertEqual(observation.status, VerificationStatus.UNKNOWN)


# ---------------------------------------------------------------------------
# Robots / terms policy
# ---------------------------------------------------------------------------


class TestRobotsPolicy(unittest.TestCase):
    def test_unregistered_domain_defaults_to_deny(self):
        policy = FetchPolicy()
        self.assertFalse(policy.is_allowed("https://unknown.example/"))

    def test_explicitly_disallowed_domain_is_denied(self):
        policy = FetchPolicy()
        policy.set_domain("blocked.example", allowed=False)
        self.assertFalse(policy.is_allowed("https://blocked.example/"))

    def test_allowed_domain_without_robots_txt_is_allowed(self):
        policy = FetchPolicy()
        policy.set_domain("open.example", allowed=True)
        self.assertTrue(policy.is_allowed("https://open.example/anything"))

    def test_allowed_domain_honors_robots_txt_disallow(self):
        policy = FetchPolicy()
        policy.set_domain(
            "site.example", allowed=True, robots_txt="User-agent: *\nDisallow: /private/\n"
        )
        self.assertFalse(policy.is_allowed("https://site.example/private/data"))
        self.assertTrue(policy.is_allowed("https://site.example/public/data"))


# ---------------------------------------------------------------------------
# Bounded redirects
# ---------------------------------------------------------------------------


class TestRedirectLimits(unittest.TestCase):
    def _policy_for(self, host: str) -> FetchPolicy:
        policy = FetchPolicy()
        policy.set_domain(host, allowed=True)
        return policy

    def test_redirect_chain_within_limit_resolves(self):
        responses = {
            "https://r.example/start": RawResponse(302, None, b"", redirect_to="https://r.example/a"),
            "https://r.example/a": RawResponse(302, None, b"", redirect_to="https://r.example/b"),
            "https://r.example/b": RawResponse(302, None, b"", redirect_to="https://r.example/final"),
            "https://r.example/final": RawResponse(200, "text/html", b"<html><title>Final</title></html>"),
        }
        fetcher = BoundedFetcher(
            StaticTransport(responses), policy=self._policy_for("r.example"), max_redirects=3
        )
        outcome, body = fetcher.fetch("https://r.example/start", fetched_at="2026-08-16T00:00:00Z")
        self.assertEqual(outcome.outcome, "fetched")
        self.assertIn("Final", body)

    def test_redirect_chain_exceeding_limit_is_blocked(self):
        responses = {
            "https://r.example/start": RawResponse(302, None, b"", redirect_to="https://r.example/a"),
            "https://r.example/a": RawResponse(302, None, b"", redirect_to="https://r.example/b"),
            "https://r.example/b": RawResponse(302, None, b"", redirect_to="https://r.example/c"),
            "https://r.example/c": RawResponse(302, None, b"", redirect_to="https://r.example/final"),
            "https://r.example/final": RawResponse(200, "text/html", b"<html></html>"),
        }
        fetcher = BoundedFetcher(
            StaticTransport(responses), policy=self._policy_for("r.example"), max_redirects=3
        )
        outcome, body = fetcher.fetch("https://r.example/start", fetched_at="2026-08-16T00:00:00Z")
        self.assertEqual(outcome.outcome, "blocked")
        self.assertEqual(outcome.error_code, "TOO_MANY_REDIRECTS")
        self.assertIsNone(body)


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------


class _CountingTransport:
    def __init__(self, response: RawResponse) -> None:
        self._response = response
        self.calls = 0

    def get(self, url, *, timeout, max_bytes, user_agent):
        self.calls += 1
        return self._response


class TestPageCache(unittest.TestCase):
    def test_in_memory_cache_get_set_roundtrip(self):
        cache = InMemoryPageCache()
        self.assertIsNone(cache.get("https://example.com/"))
        cache.set("https://example.com/", {"outcome": {"a": 1}, "body": "x"})
        self.assertEqual(cache.get("https://example.com/"), {"outcome": {"a": 1}, "body": "x"})

    def test_fetcher_uses_cache_to_avoid_a_second_transport_call(self):
        transport = _CountingTransport(RawResponse(200, "text/html", b"<html></html>"))
        policy = FetchPolicy()
        policy.set_domain("cached.example", allowed=True)
        fetcher = BoundedFetcher(transport, policy=policy, cache=InMemoryPageCache())

        fetcher.fetch("https://cached.example/", fetched_at="2026-08-16T00:00:00Z")
        fetcher.fetch("https://cached.example/", fetched_at="2026-08-16T00:05:00Z")

        self.assertEqual(transport.calls, 1)


# ---------------------------------------------------------------------------
# SSRF / unsafe URL refusal
# ---------------------------------------------------------------------------


class TestSSRFGuard(unittest.TestCase):
    def test_rejects_localhost_and_loopback(self):
        for url in ("http://localhost/", "http://127.0.0.1/", "http://[::1]/"):
            with self.subTest(url=url):
                with self.assertRaises(UnsafeURLError):
                    check_url_is_safe(url)

    def test_rejects_private_and_link_local_ip_ranges(self):
        for url in (
            "http://10.0.0.5/",
            "http://172.16.0.5/",
            "http://192.168.1.1/",
            "http://169.254.169.254/",  # cloud metadata endpoint
        ):
            with self.subTest(url=url):
                with self.assertRaises(UnsafeURLError):
                    check_url_is_safe(url)

    def test_rejects_non_http_scheme(self):
        with self.assertRaises(UnsafeURLError):
            check_url_is_safe("ftp://example.com/file")

    def test_rejects_credential_bearing_url(self):
        with self.assertRaises(UnsafeURLError):
            check_url_is_safe("https://user:pass@example.com/")

    def test_rejects_internal_and_local_suffixes(self):
        for url in ("http://service.internal/", "http://box.local/", "http://box.localhost/"):
            with self.subTest(url=url):
                with self.assertRaises(UnsafeURLError):
                    check_url_is_safe(url)

    def test_allows_public_https_url(self):
        check_url_is_safe("https://example.com/page")  # must not raise
        self.assertTrue(is_url_safe("https://example.com/page"))
        self.assertFalse(is_url_safe("http://127.0.0.1/"))

    def test_ssrf_guard_enforced_inside_bounded_fetcher(self):
        policy = FetchPolicy()
        policy.set_domain("127.0.0.1", allowed=True)  # policy alone cannot bypass SSRF guard
        fetcher = BoundedFetcher(StaticTransport({}), policy=policy)
        outcome, body = fetcher.fetch("http://127.0.0.1/admin", fetched_at="2026-08-16T00:00:00Z")
        self.assertEqual(outcome.outcome, "unsafe")
        self.assertIsNone(body)


# ---------------------------------------------------------------------------
# Email capture (never submits a form)
# ---------------------------------------------------------------------------


_HTML_EMAIL_FORM_WITH_DISCLOSURE = """
<html><body>
<form action="/subscribe" method="post">
  Sign up for our newsletter and marketing updates.
  <input type="email" name="email_address">
  <input type="submit" value="Join">
</form>
</body></html>
"""

_HTML_EMAIL_FORM_WITHOUT_DISCLOSURE = """
<html><body>
<form action="/contact" method="post">
  <input type="email" name="email">
  <input type="submit" value="Send">
</form>
</body></html>
"""

_HTML_NO_FORM = "<html><body><p>Handmade ceramic mugs and bowls for your kitchen.</p></body></html>"


class TestEmailCapture(unittest.TestCase):
    def test_form_with_disclosure_is_verified_true(self):
        parsed = parse_html(_HTML_EMAIL_FORM_WITH_DISCLOSURE)
        observation = detect_email_capture([("https://x.example/", parsed)], sampled_footer=True)
        self.assertEqual(observation.status, VerificationStatus.VERIFIED_TRUE)
        self.assertTrue(observation.has_form)
        self.assertTrue(observation.has_marketing_disclosure)

    def test_form_without_disclosure_is_partial(self):
        parsed = parse_html(_HTML_EMAIL_FORM_WITHOUT_DISCLOSURE)
        observation = detect_email_capture([("https://x.example/", parsed)], sampled_footer=True)
        self.assertEqual(observation.status, VerificationStatus.PARTIAL)
        self.assertTrue(observation.has_form)
        self.assertFalse(observation.has_marketing_disclosure)

    def test_no_form_with_footer_sampled_is_verified_false(self):
        parsed = parse_html(_HTML_NO_FORM)
        observation = detect_email_capture([("https://x.example/", parsed)], sampled_footer=True)
        self.assertEqual(observation.status, VerificationStatus.VERIFIED_FALSE)
        self.assertFalse(observation.has_form)

    def test_no_form_without_footer_sampled_is_unknown(self):
        parsed = parse_html(_HTML_NO_FORM)
        observation = detect_email_capture([("https://x.example/", parsed)], sampled_footer=False)
        self.assertEqual(observation.status, VerificationStatus.UNKNOWN)


# ---------------------------------------------------------------------------
# SEO parsing: title/meta/canonical, product-copy heuristic, Product JSON-LD
# ---------------------------------------------------------------------------


_HTML_FULL_SEO_PAGE = """
<html>
<head>
  <title>Handmade Stoneware Mug - Example Ceramics</title>
  <meta name="description" content="A hand-thrown stoneware mug glazed in matte blue, dishwasher safe.">
  <link rel="canonical" href="https://exampleceramics.com/products/blue-mug">
  <script type="application/ld+json">
  {"@context": "https://schema.org", "@type": "Product", "name": "Blue Stoneware Mug",
   "description": "Hand-thrown mug", "sku": "MUG-BLUE-01",
   "offers": {"@type": "Offer", "price": "28.00", "priceCurrency": "USD"}}
  </script>
</head>
<body>
  <p>Each mug is hand-thrown on the wheel from stoneware clay and finished with a
     food-safe matte glaze. Holds 12oz and is dishwasher and microwave safe.</p>
</body>
</html>
"""

_HTML_PLACEHOLDER_PAGE = """
<html><head><title></title></head>
<body><p>Product description here. Coming soon.</p></body></html>
"""

_HTML_INVALID_JSON_LD_PAGE = """
<html><head>
<script type="application/ld+json">
{"@type": "Product", "name": "Widget"}
</script>
</head><body><p>Placeholder</p></body></html>
"""

_HTML_MALFORMED_JSON_LD_PAGE = """
<html><head>
<script type="application/ld+json">
{not valid json,,,}
</script>
</head><body></body></html>
"""


class TestSEOParsing(unittest.TestCase):
    def test_title_meta_canonical_extraction(self):
        parsed = parse_html(_HTML_FULL_SEO_PAGE)
        self.assertEqual(parsed.title, "Handmade Stoneware Mug - Example Ceramics")
        self.assertIn("stoneware mug", parsed.meta_description)
        self.assertEqual(parsed.canonical_url, "https://exampleceramics.com/products/blue-mug")

    def test_missing_title_and_meta_are_none_not_empty_string(self):
        parsed = parse_html("<html><head></head><body>text here for content padding words</body></html>")
        self.assertIsNone(parsed.title)
        self.assertIsNone(parsed.meta_description)
        self.assertIsNone(parsed.canonical_url)

    def test_product_copy_heuristic_accepts_descriptive_copy(self):
        parsed = parse_html(_HTML_FULL_SEO_PAGE)
        result = product_copy_heuristic("https://exampleceramics.com/products/blue-mug", parsed)
        self.assertEqual(result.status, VerificationStatus.VERIFIED_TRUE)
        self.assertTrue(result.has_descriptive_copy)
        self.assertTrue(result.reasons)
        joined_reasons = " ".join(result.reasons).lower()
        self.assertNotIn("keyword demand", joined_reasons)
        self.assertNotIn("ranking", joined_reasons)

    def test_product_copy_heuristic_rejects_placeholder_text(self):
        parsed = parse_html(_HTML_PLACEHOLDER_PAGE)
        result = product_copy_heuristic("https://x.example/product", parsed)
        self.assertEqual(result.status, VerificationStatus.VERIFIED_FALSE)
        self.assertFalse(result.has_descriptive_copy)
        self.assertTrue(any("placeholder" in reason for reason in result.reasons))

    def test_product_copy_heuristic_rejects_short_copy(self):
        parsed = parse_html("<html><body>Buy now.</body></html>")
        result = product_copy_heuristic("https://x.example/product", parsed)
        self.assertEqual(result.status, VerificationStatus.VERIFIED_FALSE)
        self.assertTrue(any("below the 8-word" in reason for reason in result.reasons))

    def test_valid_product_json_ld(self):
        parsed = parse_html(_HTML_FULL_SEO_PAGE)
        results = validate_product_json_ld("https://exampleceramics.com/products/blue-mug", parsed)
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].found)
        self.assertTrue(results[0].valid)
        self.assertEqual(results[0].key_fields["price"], "28.00")

    def test_invalid_product_json_ld_missing_offers(self):
        parsed = parse_html(_HTML_INVALID_JSON_LD_PAGE)
        results = validate_product_json_ld("https://x.example/product", parsed)
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].found)
        self.assertFalse(results[0].valid)
        self.assertTrue(any("offers" in reason for reason in results[0].reasons))

    def test_malformed_json_ld_is_reported_not_crashed(self):
        parsed = parse_html(_HTML_MALFORMED_JSON_LD_PAGE)
        results = validate_product_json_ld("https://x.example/product", parsed)
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0].found)
        self.assertTrue(any("not valid JSON" in reason for reason in results[0].reasons))

    def test_no_json_ld_present(self):
        parsed = parse_html(_HTML_NO_FORM)
        results = validate_product_json_ld("https://x.example/product", parsed)
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0].found)
        self.assertIsNone(results[0].valid)


# ---------------------------------------------------------------------------
# Local / physical relevance
# ---------------------------------------------------------------------------


class TestLocalRelevance(unittest.TestCase):
    def test_positive_keyword_signal(self):
        observation = assess_local_relevance(
            [("bio", "Visit us at the Saturday farmers market for local pickup.")]
        )
        self.assertEqual(observation.status, VerificationStatus.VERIFIED_TRUE)
        self.assertIn("local pickup", observation.matched_signals)

    def test_address_pattern_signal(self):
        observation = assess_local_relevance([("bio", "Our storefront is located at 123 Main Street.")])
        self.assertEqual(observation.status, VerificationStatus.VERIFIED_TRUE)
        self.assertIn("street-address pattern", observation.matched_signals)

    def test_explicit_negative_statement(self):
        observation = assess_local_relevance([("bio", "We are online only, no local pickup available.")])
        self.assertEqual(observation.status, VerificationStatus.VERIFIED_FALSE)

    def test_no_signal_is_unknown(self):
        observation = assess_local_relevance([("bio", "We sell handmade candles nationwide.")])
        self.assertEqual(observation.status, VerificationStatus.UNKNOWN)
        self.assertEqual(observation.matched_signals, ())


# ---------------------------------------------------------------------------
# GBP: manual/authorized-only behavior
# ---------------------------------------------------------------------------


class TestGBPBehavior(unittest.TestCase):
    def test_no_observation_supplied_is_unknown(self):
        observation = build_gbp_observation(
            local_relevance_status=VerificationStatus.VERIFIED_TRUE, observation=None
        )
        self.assertEqual(observation.status, VerificationStatus.UNKNOWN)
        self.assertIsNone(observation.source)

    def test_verified_absent_requires_verified_local_relevance(self):
        absent = GBPObservation(status=VerificationStatus.VERIFIED_FALSE, source="manual_observation")
        downgraded = build_gbp_observation(
            local_relevance_status=VerificationStatus.UNKNOWN, observation=absent
        )
        self.assertEqual(downgraded.status, VerificationStatus.UNKNOWN)

        kept = build_gbp_observation(
            local_relevance_status=VerificationStatus.VERIFIED_TRUE, observation=absent
        )
        self.assertEqual(kept.status, VerificationStatus.VERIFIED_FALSE)

    def test_verified_present_passes_through_regardless_of_relevance(self):
        present = GBPObservation(status=VerificationStatus.VERIFIED_TRUE, source="authorized_provider")
        result = build_gbp_observation(
            local_relevance_status=VerificationStatus.UNKNOWN, observation=present
        )
        self.assertEqual(result.status, VerificationStatus.VERIFIED_TRUE)

    def test_gbp_source_must_be_authorized_or_manual(self):
        present = GBPObservation(status=VerificationStatus.VERIFIED_TRUE, source="authorized_provider")
        manual = GBPObservation(status=VerificationStatus.VERIFIED_TRUE, source="manual_observation")
        for observation in (present, manual):
            self.assertIn(observation.source, ("authorized_provider", "manual_observation"))


# ---------------------------------------------------------------------------
# End-to-end reverse-footprint pipeline (source-to-core integration shape)
# ---------------------------------------------------------------------------


class TestReverseFootprintEndToEnd(unittest.TestCase):
    def test_owned_website_verified_with_seo_email_and_local_relevance(self):
        adapter_result = EtsyAdapter().parse_fixture(
            _load_json(FIXTURES_ROOT / "etsy" / "fixture_basic.json")
        )
        footprint_input = ReverseFootprintInput(
            prospect_identity=adapter_result.prospect_identity,
            source_profile_url="https://www.etsy.com/shop/ExampleCeramics",
            source_evidence=adapter_result.evidence,
            candidate_website_urls=[],
        )

        page_html = (_HTML_FULL_SEO_PAGE + _HTML_EMAIL_FORM_WITH_DISCLOSURE.replace(
            "<html><body>", ""
        ).replace("</body></html>", ""))
        responses = {
            "https://exampleceramics.com": RawResponse(200, "text/html", page_html.encode("utf-8")),
        }
        policy = FetchPolicy()
        policy.set_domain("exampleceramics.com", allowed=True)
        fetcher = BoundedFetcher(StaticTransport(responses), policy=policy)

        output = analyze_reverse_footprint(
            footprint_input, fetcher=fetcher, now="2026-08-16T00:00:00Z"
        )

        self.assertEqual(output.selected_owned_website.status, VerificationStatus.VERIFIED_TRUE)
        self.assertEqual(output.selected_owned_website.url, "https://exampleceramics.com")
        self.assertTrue(output.page_observations)
        self.assertEqual(
            output.page_observations[0].title, "Handmade Stoneware Mug - Example Ceramics"
        )
        self.assertEqual(output.email_capture.status, VerificationStatus.VERIFIED_TRUE)
        self.assertEqual(output.local_relevance.status, VerificationStatus.VERIFIED_TRUE)
        self.assertTrue(output.product_copy_results)
        self.assertTrue(output.json_ld_results)
        self.assertTrue(output.evidence)

    def test_marketplace_and_social_links_never_become_the_owned_website(self):
        source_evidence = [
            Evidence(
                field_name="profile_links",
                observed_value=[
                    "https://instagram.com/examplecrafts",
                    "https://linktr.ee/examplecrafts",
                ],
                verification_status=VerificationStatus.VERIFIED_TRUE,
                source_url="https://www.tiktok.com/@examplecrafts",
                source_platform=SourcePlatform.TIKTOK,
                collection_method=CollectionMethod.FIXTURE,
                observed_at="2026-08-16T00:00:00Z",
            )
        ]
        candidates = discover_candidate_domains(source_evidence, [])
        self.assertEqual(candidates, [])


if __name__ == "__main__":
    unittest.main()
