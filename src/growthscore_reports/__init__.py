"""Report automation and delivery scaffolding for GROWTHSCORE-OPS.

Zero third-party dependencies, zero network calls, zero LLM calls. See
docs/SYSTEM_SPEC.md section 10 (report renderer contract) and section 11
(service modules and custom-build gate).
"""

from .language import LanguagePack, load_language_pack
from .metrics import ClientMetric, ClientMetricsTemplate
from .models import BlockerItem, EvidenceRef, GapEntry, ProspectReportSnapshot, UnknownItem
from .registry import ModuleRegistry, ScopeItem, evaluate_scope_fit, load_registry
from .renderer import RenderResult, ReportRefused, evaluate_publication_gate, render_report

__all__ = [
    "ProspectReportSnapshot",
    "GapEntry",
    "EvidenceRef",
    "UnknownItem",
    "BlockerItem",
    "LanguagePack",
    "load_language_pack",
    "render_report",
    "evaluate_publication_gate",
    "ReportRefused",
    "RenderResult",
    "ModuleRegistry",
    "load_registry",
    "evaluate_scope_fit",
    "ScopeItem",
    "ClientMetricsTemplate",
    "ClientMetric",
]
