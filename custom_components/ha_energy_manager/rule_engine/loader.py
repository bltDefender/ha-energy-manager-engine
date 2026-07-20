"""YAML rule package loader.

Loads and validates rule packages from YAML files.  Each YAML file may
contain one ``RulePackage`` with multiple ``Rule`` definitions.

YAML schema::

    version: "1.0.0"
    name: "Standard Rules"
    author: "ha-energy-manager"
    description: "Default rule set for PV + battery + EV optimisation"
    rules:
      - name: "pv_surplus_vehicle_charge"
        version: "1.0.0"
        description: "Charge vehicle on PV surplus"
        priority: 70
        conditions:
          - field: "vehicle_connected"
            operator: "=="
            value: true
          - field: "remaining_pv_energy_kwh"
            operator: ">"
            field_ref: "vehicle_energy_needed_kwh"
        result:
          wallbox_mode: "charge"
          wallbox_current_a: "auto"
        reason: "PV surplus is sufficient to charge the vehicle."
        author: "ha-energy-manager"
        enabled: true
        tags: ["vehicle", "pv"]
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

from custom_components.ha_energy_manager.models.rule import (
    Rule,
    RuleCondition,
    RulePackage,
    RuleResult,
)

_LOGGER = logging.getLogger(__name__)

_REQUIRED_PACKAGE_KEYS = {"version", "name", "rules"}
_REQUIRED_RULE_KEYS = {"name", "version", "description", "priority", "conditions", "result", "reason"}
_VALID_OPERATORS = {"==", "!=", ">", ">=", "<", "<=", "is_true", "is_false", "is_none", "is_not_none"}


class RuleLoadError(Exception):
    """Raised when a rule package file cannot be loaded or is invalid."""


def _parse_condition(raw: dict[str, Any], rule_name: str) -> RuleCondition:
    """Parse a single condition dict into a ``RuleCondition``."""
    if "field" not in raw:
        raise RuleLoadError(
            f"Rule '{rule_name}': condition missing required key 'field'"
        )
    if "operator" not in raw:
        raise RuleLoadError(
            f"Rule '{rule_name}': condition for field '{raw['field']}' "
            "missing required key 'operator'"
        )
    operator = raw["operator"]
    if operator not in _VALID_OPERATORS:
        raise RuleLoadError(
            f"Rule '{rule_name}': unknown operator '{operator}'. "
            f"Valid operators: {sorted(_VALID_OPERATORS)}"
        )
    return RuleCondition(
        field=raw["field"],
        operator=operator,
        value=raw.get("value"),
        field_ref=raw.get("field_ref"),
    )


def _parse_rule(raw: dict[str, Any]) -> Rule:
    """Parse a single rule dict into a ``Rule``."""
    missing = _REQUIRED_RULE_KEYS - raw.keys()
    if missing:
        raise RuleLoadError(
            f"Rule '{raw.get('name', '<unknown>')}' is missing required keys: {missing}"
        )

    conditions = [
        _parse_condition(c, raw["name"])
        for c in raw["conditions"]
    ]

    result = RuleResult(actions=dict(raw["result"]))

    return Rule(
        name=raw["name"],
        version=raw["version"],
        description=raw["description"],
        priority=int(raw["priority"]),
        conditions=conditions,
        result=result,
        reason=raw["reason"],
        author=raw.get("author", "unknown"),
        enabled=raw.get("enabled", True),
        tags=list(raw.get("tags", [])),
    )


def _parse_package(raw: dict[str, Any], source_path: Path) -> RulePackage:
    """Parse the top-level YAML structure into a ``RulePackage``."""
    missing = _REQUIRED_PACKAGE_KEYS - raw.keys()
    if missing:
        raise RuleLoadError(
            f"Rule package '{source_path}' is missing required keys: {missing}"
        )

    rules: list[Rule] = []
    for raw_rule in raw["rules"]:
        try:
            rule = _parse_rule(raw_rule)
            rules.append(rule)
        except RuleLoadError:
            raise
        except Exception as exc:
            raise RuleLoadError(
                f"Failed to parse rule '{raw_rule.get('name', '<unknown>')}' "
                f"in '{source_path}': {exc}"
            ) from exc

    return RulePackage(
        name=raw.get("name", source_path.stem),
        version=raw["version"],
        author=raw.get("author", "unknown"),
        description=raw.get("description", ""),
        rules=rules,
    )


class RuleLoader:
    """Loads ``RulePackage`` objects from YAML files or directories.

    Usage::

        loader = RuleLoader()
        packages = loader.load_directory(Path("/config/ha_energy_manager/rules"))
        all_rules = loader.collect_enabled_rules(packages)
    """

    def load_file(self, path: Path) -> RulePackage:
        """Load and parse a single YAML rule package file.

        Raises:
            RuleLoadError: If the file cannot be read or the schema is invalid.
        """
        _LOGGER.debug("Loading rule package from '%s'", path)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise RuleLoadError(f"Cannot read rule file '{path}': {exc}") from exc

        try:
            raw = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            raise RuleLoadError(
                f"YAML parse error in rule file '{path}': {exc}"
            ) from exc

        if not isinstance(raw, dict):
            raise RuleLoadError(
                f"Rule file '{path}' must contain a YAML mapping at the top level"
            )

        package = _parse_package(raw, path)
        _LOGGER.info(
            "Loaded rule package '%s' v%s with %d rule(s) from '%s'",
            package.name,
            package.version,
            len(package.rules),
            path,
        )
        return package

    def load_directory(self, directory: Path) -> list[RulePackage]:
        """Load all ``*.yaml`` files from ``directory`` as rule packages.

        Files that fail to load are logged as errors and skipped so that a
        single bad file does not prevent other packages from loading.
        """
        if not directory.is_dir():
            _LOGGER.warning(
                "Rule directory '%s' does not exist – no packages loaded", directory
            )
            return []

        packages: list[RulePackage] = []
        for yaml_file in sorted(directory.glob("*.yaml")):
            try:
                packages.append(self.load_file(yaml_file))
            except RuleLoadError as exc:
                _LOGGER.error("Skipping rule file '%s': %s", yaml_file, exc)

        _LOGGER.info(
            "Loaded %d rule package(s) from directory '%s'", len(packages), directory
        )
        return packages

    @staticmethod
    def collect_enabled_rules(packages: list[RulePackage]) -> list[Rule]:
        """Return all enabled rules from a list of packages, sorted by priority (desc)."""
        rules: list[Rule] = []
        for package in packages:
            for rule in package.rules:
                if rule.enabled:
                    rules.append(rule)
        rules.sort(key=lambda r: r.priority, reverse=True)
        return rules
