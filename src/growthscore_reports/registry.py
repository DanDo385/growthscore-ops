"""Delivery service-module registry and scope-fit comparison.

Implements docs/SYSTEM_SPEC.md section 11 (service modules and custom-build
gate) and the lane C delivery module registry requirement. This module
defines interface boundaries and configuration only -- it does not build a
storefront, deploy a chatbot, connect ad accounts, or touch any external
service.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

# docs/SYSTEM_SPEC.md prompts/claude-reports.md "Delivery module registry".
KNOWN_MODULE_CODES = frozenset(
    {
        "WEBSITE_BUILD",
        "SEO_IMPLEMENTATION",
        "GBP_SETUP",
        "SOCIAL_CONTENT_WORKFLOW",
        "AD_ACCOUNT_SETUP",
        "CHATBOT_AGENT_DEPLOYMENT",
        "ONGOING_REPORTING",
    }
)

TEMPLATED_FIT = "templated_fit"
CONFIGURATION_NEEDED = "configuration_needed"
CUSTOM_BUILD_REVIEW = "custom_build_review"

_STATUS_SEVERITY = {TEMPLATED_FIT: 0, CONFIGURATION_NEEDED: 1, CUSTOM_BUILD_REVIEW: 2}


class RegistryValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ServiceModule:
    code: str
    version: str
    supported_configuration: dict[str, tuple[str, ...]]
    required_configuration_keys: tuple[str, ...]
    prerequisites: tuple[str, ...]
    deliverables: tuple[str, ...]
    exclusions: tuple[str, ...]
    operator_hours_min: float
    operator_hours_max: float
    verification_checklist: tuple[str, ...]
    maintenance_obligations: tuple[str, ...]

    def __post_init__(self):
        if self.code not in KNOWN_MODULE_CODES:
            raise RegistryValidationError(f"unknown module code {self.code!r}, expected one of {sorted(KNOWN_MODULE_CODES)}")
        if self.operator_hours_min < 0 or self.operator_hours_max < self.operator_hours_min:
            raise RegistryValidationError(
                f"module {self.code}: operator_hours_min/max must satisfy 0 <= min <= max"
            )
        for key in self.required_configuration_keys:
            if key not in self.supported_configuration:
                raise RegistryValidationError(
                    f"module {self.code}: required_configuration_keys entry {key!r} is not in supported_configuration"
                )
        if not self.deliverables:
            raise RegistryValidationError(f"module {self.code}: deliverables must not be empty")
        if not self.verification_checklist:
            raise RegistryValidationError(f"module {self.code}: verification_checklist must not be empty")

    @staticmethod
    def from_dict(data: dict) -> ServiceModule:
        if not isinstance(data, dict):
            raise RegistryValidationError("module entry must be an object")
        try:
            supported_configuration = {
                k: tuple(v) for k, v in data["supported_configuration"].items()
            }
            return ServiceModule(
                code=data["code"],
                version=data["version"],
                supported_configuration=supported_configuration,
                required_configuration_keys=tuple(data.get("required_configuration_keys", [])),
                prerequisites=tuple(data.get("prerequisites", [])),
                deliverables=tuple(data["deliverables"]),
                exclusions=tuple(data.get("exclusions", [])),
                operator_hours_min=float(data["operator_hours_min"]),
                operator_hours_max=float(data["operator_hours_max"]),
                verification_checklist=tuple(data["verification_checklist"]),
                maintenance_obligations=tuple(data.get("maintenance_obligations", [])),
            )
        except KeyError as exc:
            raise RegistryValidationError(f"module entry missing required field: {exc}") from exc


@dataclass(frozen=True)
class ModuleRegistry:
    modules: dict[str, ServiceModule] = field(default_factory=dict)

    def get(self, code: str) -> ServiceModule | None:
        return self.modules.get(code)

    def __contains__(self, code: str) -> bool:
        return code in self.modules


def load_registry(path: str | Path) -> ModuleRegistry:
    path = Path(path)
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RegistryValidationError(f"could not read registry at {path}: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RegistryValidationError(f"{path}: invalid JSON: {exc}") from exc
    return registry_from_dict(data)


def registry_from_dict(data: dict) -> ModuleRegistry:
    if not isinstance(data, dict) or "modules" not in data:
        raise RegistryValidationError("registry document must be an object with a 'modules' list")
    modules = {}
    for entry in data["modules"]:
        module = ServiceModule.from_dict(entry)
        if module.code in modules:
            raise RegistryValidationError(f"duplicate module code {module.code!r} in registry")
        modules[module.code] = module
    missing = KNOWN_MODULE_CODES - modules.keys()
    if missing:
        raise RegistryValidationError(f"registry is missing required module codes: {sorted(missing)}")
    return ModuleRegistry(modules=modules)


# --- scope-fit comparison -------------------------------------------------


@dataclass(frozen=True)
class ScopeItem:
    module_code: str
    configuration: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ModuleFitResult:
    module_code: str
    status: str
    unsupported_requirements: tuple[str, ...]
    estimated_hours_min: float | None
    estimated_hours_max: float | None


@dataclass(frozen=True)
class ScopeFitReport:
    overall_status: str
    module_results: tuple[ModuleFitResult, ...]
    unsupported_requirements: tuple[str, ...]
    estimated_standard_hours_min: float
    estimated_standard_hours_max: float
    estimate_label: str = "ESTIMATE ONLY -- derived from registered module configuration, not a committed quote"


def _evaluate_module_fit(module: ServiceModule | None, item: ScopeItem) -> ModuleFitResult:
    if module is None:
        return ModuleFitResult(
            module_code=item.module_code,
            status=CUSTOM_BUILD_REVIEW,
            unsupported_requirements=(f"{item.module_code}: no registered module (unsupported requirement)",),
            estimated_hours_min=None,
            estimated_hours_max=None,
        )

    unsupported: list[str] = []
    for key, value in item.configuration.items():
        if key not in module.supported_configuration:
            unsupported.append(f"{module.code}:{key} (unknown configuration key)")
        elif value not in module.supported_configuration[key]:
            unsupported.append(f"{module.code}:{key}={value} (unsupported value)")

    if unsupported:
        return ModuleFitResult(
            module_code=module.code,
            status=CUSTOM_BUILD_REVIEW,
            unsupported_requirements=tuple(unsupported),
            estimated_hours_min=module.operator_hours_min,
            estimated_hours_max=module.operator_hours_max,
        )

    missing_required = [k for k in module.required_configuration_keys if k not in item.configuration]
    if missing_required:
        return ModuleFitResult(
            module_code=module.code,
            status=CONFIGURATION_NEEDED,
            unsupported_requirements=tuple(
                f"{module.code}:{k} (configuration required, not specified)" for k in missing_required
            ),
            estimated_hours_min=module.operator_hours_min,
            estimated_hours_max=module.operator_hours_max,
        )

    return ModuleFitResult(
        module_code=module.code,
        status=TEMPLATED_FIT,
        unsupported_requirements=(),
        estimated_hours_min=module.operator_hours_min,
        estimated_hours_max=module.operator_hours_max,
    )


def evaluate_scope_fit(registry: ModuleRegistry, scope: list[ScopeItem]) -> ScopeFitReport:
    if not scope:
        raise RegistryValidationError("scope must contain at least one requested module")

    results = [_evaluate_module_fit(registry.get(item.module_code), item) for item in scope]

    overall_status = max((r.status for r in results), key=lambda s: _STATUS_SEVERITY[s])

    unsupported = tuple(req for r in results for req in r.unsupported_requirements)

    standard_results = [r for r in results if r.status in (TEMPLATED_FIT, CONFIGURATION_NEEDED)]
    hours_min = sum(r.estimated_hours_min for r in standard_results)
    hours_max = sum(r.estimated_hours_max for r in standard_results)

    return ScopeFitReport(
        overall_status=overall_status,
        module_results=tuple(results),
        unsupported_requirements=unsupported,
        estimated_standard_hours_min=hours_min,
        estimated_standard_hours_max=hours_max,
    )
