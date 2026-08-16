"""Explicit robots/terms fetch policy.

Per SYSTEM_SPEC.md section 8 and the lane B brief: "respect explicit
robots/terms policy configuration; default to deny when policy is
unresolved." This module never fetches robots.txt itself (that would be an
uncontrolled network call inside the default test path); it evaluates a
policy object the caller must construct explicitly, optionally from
robots.txt text the caller fetched and cached through the same bounded
fetcher constraints as any other page.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser


@dataclass
class DomainPolicy:
    """Policy for one domain.

    ``allowed`` is an explicit operator decision (e.g. platform ToS or a
    signed agreement reviewed outside this repository) that this domain may
    be fetched at all. ``robots_txt`` is optional robots.txt content the
    caller already retrieved; when present it is honored in addition to
    ``allowed``, never instead of it.
    """

    allowed: bool
    robots_txt: str | None = None


@dataclass
class FetchPolicy:
    """Per-domain fetch policy. A domain absent from ``domains`` is denied."""

    domains: dict[str, DomainPolicy] = field(default_factory=dict)
    user_agent: str = "GrowthScoreOpsBot/0.1"

    def set_domain(self, domain: str, *, allowed: bool, robots_txt: str | None = None) -> None:
        self.domains[domain.lower()] = DomainPolicy(allowed=allowed, robots_txt=robots_txt)

    def is_allowed(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        policy = self.domains.get(host)
        if policy is None or not policy.allowed:
            return False
        if policy.robots_txt is None:
            return True
        parser = RobotFileParser()
        parser.parse(policy.robots_txt.splitlines())
        return parser.can_fetch(self.user_agent, url)
