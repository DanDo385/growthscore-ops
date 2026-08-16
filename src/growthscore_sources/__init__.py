"""Lane B: source adapters and reverse-footprint analysis.

Implements the platform-adapter contract (SYSTEM_SPEC.md section 7) and the
reverse-footprint contract (SYSTEM_SPEC.md section 8). Does not implement
the core database, CRM, outreach renderer, or report template; see
``contracts.py`` for the local protocol/model boundary this package uses
until a core lane package exists to reconcile with.
"""

__version__ = "0.1.0"
