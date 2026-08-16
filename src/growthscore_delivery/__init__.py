"""Config-driven static storefront and approved-answer FAQ module.

Zero third-party dependencies, zero network calls, zero LLM calls. See
prompts/claude-delivery-modules.md (lane D) and
modules/storefront_faq/DELIVERY_BOUNDARIES.md for the product boundary.

This module builds a static owned catalog site whose purchase actions link
to existing, allowlisted marketplace URLs, plus a deterministic
approved-answer FAQ widget with human handoff. It does not implement
checkout, payments, order mutation, account lookup, or free-form AI
customer service.
"""

from .build import BuildRefused, BuildResult, build_site, render_site_files
from .faq import FaqMatch, match_question
from .manifest import MODULE_VERSION, config_hash
from .schema import ConfigValidationError, ValidatedConfig, validate_config
from .verify import VerifyResult, verify_dir

__all__ = [
    "BuildRefused",
    "BuildResult",
    "build_site",
    "render_site_files",
    "FaqMatch",
    "match_question",
    "MODULE_VERSION",
    "config_hash",
    "ConfigValidationError",
    "ValidatedConfig",
    "validate_config",
    "VerifyResult",
    "verify_dir",
]
