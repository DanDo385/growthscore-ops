# Platform access matrix — lane B (source adapters)

Version: 0.1.0
Scope: `src/growthscore_sources/platforms/`

This matrix separates locally inspectable implementation facts from external
platform-access claims. An external claim is `VERIFIED` only when this
repository retains official-source evidence for that specific claim. The
operator research retained sufficient official-source evidence for the
existence of Etsy Open API documentation and TikTok developer solutions. It
did not retain official excerpts for the detailed Whatnot, eBay, or Instagram
claims that appeared in an earlier draft. Those details are therefore
`UNVERIFIED` here rather than presented from model memory.

No platform module in this repository implements a network client. Every
adapter's `fetch_official()` (`src/growthscore_sources/platforms/base.py`)
unconditionally returns an `AUTHORIZED_SOURCE_UNAVAILABLE` blocker. The only
enabled collection modes are `fixture` and `manual_import`.

## Etsy

| Field | Status |
|---|---|
| Official API program exists | VERIFIED — Etsy Open API v3 at `developers.etsy.com/documentation/`, OAuth 2.0 |
| Scopes for this use case (public per-shop sales/review/follower counts, no seller auth) | UNVERIFIED — not confirmed against the live API reference from within this repository |
| Eligibility / application process | UNVERIFIED |
| Rate limits | UNVERIFIED — no specific numeric limit confirmed in repository research |
| Third-party read access to another seller's counts without their authorization | UNVERIFIED — likely requires shop-owner OAuth per the API's general shape, not confirmed |
| Permitted implementation mode in this lane | `fixture`, `manual_import` only |
| Network client implemented | No |
| Doc URL | https://developers.etsy.com/documentation/ |

## Whatnot

| Field | Status |
|---|---|
| Official API program exists | UNVERIFIED — candidate documentation URL recorded, but no official excerpt is retained in this repository |
| Program status | UNVERIFIED |
| API shape | UNVERIFIED |
| Scopes for third-party read of another seller's public sales/follower/review counts | UNVERIFIED |
| Rate limits | UNVERIFIED |
| Permitted implementation mode in this lane | VERIFIED LOCALLY — `fixture`, `manual_import` only |
| Network client implemented | VERIFIED LOCALLY — No |
| Candidate documentation URL | https://developers.whatnot.com/docs |

## eBay

| Field | Status |
|---|---|
| Official developer program/API availability | UNVERIFIED in this repository — candidate official URL recorded, no retained official excerpt |
| Application process or approval timing | UNVERIFIED |
| Endpoint exposing a seller's public feedback score, items-sold count, or follower count without seller authorization | UNVERIFIED |
| Rate limits | UNVERIFIED |
| Permitted implementation mode in this lane | VERIFIED LOCALLY — `fixture`, `manual_import` only |
| Network client implemented | VERIFIED LOCALLY — No |
| Candidate documentation URL | https://developer.ebay.com/ |

## Instagram

| Field | Status |
|---|---|
| Official API program availability | UNVERIFIED in this repository — candidate official URL recorded, no retained official excerpt |
| Basic Display API status | UNVERIFIED |
| Business/Creator account scopes and App Review requirements | UNVERIFIED |
| Authorized path for reading an unconnected prospect account's public counts | UNVERIFIED |
| Rate limits | UNVERIFIED |
| Permitted implementation mode in this lane | VERIFIED LOCALLY — `fixture`, `manual_import` only |
| Network client implemented | VERIFIED LOCALLY — No |
| Candidate documentation URL | https://developers.facebook.com/docs/instagram-platform |

## TikTok

| Field | Status |
|---|---|
| Official developer solutions exist | VERIFIED — retained operator research identifies TikTok's official developer site and distinct developer solutions |
| Display API scope for this use case | UNVERIFIED — the retained evidence does not establish arbitrary prospect lookup permissions |
| Distinct authorized path for this system's use case | UNVERIFIED |
| Rate limits | UNVERIFIED |
| Permitted implementation mode in this lane | VERIFIED LOCALLY — `fixture`, `manual_import` only |
| Network client implemented | VERIFIED LOCALLY — No |
| Documentation URL | https://developers.tiktok.com/ |

## Cross-platform notes

- No platform in this matrix has a confirmed, current, numeric rate limit
  recorded in this repository. Any rate limit stated in code comments or
  future documentation must be re-verified against live platform
  documentation before a network client is enabled.
- No platform's adapter in this repository reads another account's private
  or authentication-gated data. Every adapter's only enabled paths are
  operator-supplied fixtures and manual JSON/CSV imports.
- Google Business Profile is never fetched by scraping Google Maps/GBP pages
  (prohibited by the lane brief). GBP status is read only from an
  authorized-provider interface (`footprint/gbp.py:GBPProvider`, not
  implemented) or explicit manual observation evidence.
- Enabling a real network client for any platform requires: (1) confirming
  the specific endpoint, scope, and rate limit against that platform's live
  documentation, (2) supplying credentials outside this repository, and (3) a
  reviewed change outside this lane's current scope — see
  `src/growthscore_sources/platforms/base.py:PlatformAdapter.fetch_official`.
