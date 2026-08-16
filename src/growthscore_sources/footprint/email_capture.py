"""Email-capture detection from already-fetched, statically-parsed HTML.

This module never submits a form. It only inspects markup returned by the
bounded fetcher (a plain GET) for the presence of an email-collecting form
and nearby marketing-disclosure language.
"""

from __future__ import annotations

from ..contracts import VerificationStatus
from .html_parser import ParsedPage
from .models import EmailCaptureObservation

_DISCLOSURE_KEYWORDS = (
    "newsletter",
    "subscribe",
    "sign up",
    "sign-up",
    "signup",
    "marketing",
    "promo",
    "updates",
    "consent",
    "unsubscribe",
)


def _form_collects_email(form) -> bool:
    for input_field in form.input_types:
        if input_field["type"] == "email":
            return True
        if "email" in input_field["name"]:
            return True
    return False


def _has_disclosure(text: str) -> bool:
    lowered = text.lower()
    return any(keyword in lowered for keyword in _DISCLOSURE_KEYWORDS)


def detect_email_capture(
    pages: list[tuple[str, ParsedPage]],
    *,
    sampled_footer: bool,
) -> EmailCaptureObservation:
    if not pages:
        return EmailCaptureObservation(
            status=VerificationStatus.UNKNOWN,
            has_form=None,
            has_marketing_disclosure=None,
            reasons=("no pages were successfully fetched to inspect for an email-capture form",),
        )

    for url, parsed in pages:
        for form in parsed.forms:
            if not _form_collects_email(form):
                continue
            disclosure = _has_disclosure(form.text_near_form) or _has_disclosure(parsed.text_content)
            if disclosure:
                return EmailCaptureObservation(
                    status=VerificationStatus.VERIFIED_TRUE,
                    has_form=True,
                    has_marketing_disclosure=True,
                    sample_url=url,
                    reasons=(
                        "found a form with an email-type or email-named input",
                        "found marketing-disclosure language near the form or on the page",
                    ),
                )
            return EmailCaptureObservation(
                status=VerificationStatus.PARTIAL,
                has_form=True,
                has_marketing_disclosure=False,
                sample_url=url,
                reasons=(
                    "found a form with an email-type or email-named input",
                    "no marketing-disclosure language found near the form or on the page; "
                    "function cannot be safely verified without submitting the form, which this "
                    "system never does",
                ),
            )

    if sampled_footer:
        return EmailCaptureObservation(
            status=VerificationStatus.VERIFIED_FALSE,
            has_form=False,
            has_marketing_disclosure=None,
            reasons=("no email-capture form found on sampled primary pages or footer",),
        )

    return EmailCaptureObservation(
        status=VerificationStatus.UNKNOWN,
        has_form=None,
        has_marketing_disclosure=None,
        reasons=(
            "no email-capture form found on the pages sampled, but the footer was not among "
            "the sampled pages, so absence is not verified",
        ),
    )
