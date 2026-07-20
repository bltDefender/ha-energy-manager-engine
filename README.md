# HA Energy Manager

**Home Assistant Energy Decision Engine (HA-EDE)**

A fully modular, forecast-based energy management integration for Home Assistant.
Optimises energy flows between PV systems, battery storage, electric vehicles and
dynamic electricity tariffs.

---

## Architecture

```
Adapter
  ↓
Forecast Engine
  ↓
Rule Engine
  ↓
Decision Engine   ← computes Soll-Zustand only – never controls devices
  ↓
Controller        ← translates Soll-Zustand into device commands
  ↓
Devices
```

Each layer has strictly defined responsibilities.
No layer may take on the responsibilities of another.

### Decision Engine contract

The Decision Engine **never** issues device commands.
It computes a complete, device-independent **target state (Soll-Zustand)** only.
The Controller layer is solely responsible for executing that state.

---

## Features

- **YAML-based Rule Engine** – all domain logic is in YAML rule packages; no business rules are hard-coded in Python
- **Pluggable Forecast Providers** – Solcast, Forecast.Solar, fallback; new providers need no changes to the engine
- **Full Transparency** – every decision is fully auditable (which rules were evaluated, which matched, which rule won)
- **Configurable Priorities** – all optimisation goals are user-configurable
- **Herstellerunabhängig** – no manufacturer-specific code in the Decision Engine
- **Async / non-blocking** – fully async, no blocking calls
- **Config Flow** – multi-step configuration wizard in Home Assistant

---

## Project Structure

```
custom_components/ha_energy_manager/
├── __init__.py                       # Integration entry point (async_setup_entry)
├── manifest.json
├── const.py                          # All constants and config keys
├── config_flow.py                    # Multi-step Config Flow + Options Flow
├── coordinator.py                    # DataUpdateCoordinator – orchestrates one decision cycle
├── sensor.py / select.py             # HA platform entry points
├── strings.json                      # UI strings
│
├── models/                           # Pure data models (no logic, no HA imports)
│   ├── sensor_data.py                # Normalised sensor input models
│   ├── forecast.py                   # Forecast data models
│   ├── state.py                      # OperatingMode, OptimizationGoal, PriorityConfig
│   ├── rule.py                       # Rule, RuleCondition, RuleResult, RuleEvaluationResult
│   ├── target_state.py               # TargetState (Soll-Zustand) – Decision Engine output
│   └── decision_result.py            # DecisionRecord – full audit trail
│
├── adapter/                          # Layer 1: read + normalise HA entities
│   ├── base.py                       # AdapterProtocol
│   └── home_assistant_adapter.py     # Reads HA states → SensorData
│
├── forecast/                         # Layer 2: pluggable forecast providers
│   ├── base.py                       # ForecastProvider protocol
│   ├── fallback.py                   # Zero/conservative fallback
│   ├── solcast.py                    # Solcast API provider
│   ├── forecast_solar.py             # Forecast.Solar provider
│   └── service.py                    # Aggregates providers → ForecastData
│
├── rule_engine/                      # Layer 3: YAML rule evaluation
│   ├── loader.py                     # Loads + validates YAML rule packages
│   ├── condition_evaluator.py        # Evaluates rule conditions against context
│   ├── conflict_resolver.py          # Priority-based conflict resolution
│   └── engine.py                     # Main Rule Engine
│
├── decision_engine/                  # Layer 4: pure Soll-Zustand computation
│   ├── context_builder.py            # SensorData + ForecastData → flat context dict
│   └── engine.py                     # Computes TargetState from context + rules
│
├── controller/                       # Layer 5: Soll-Zustand execution
│   ├── base.py                       # ControllerProtocol, ControllerResult
│   └── home_assistant_controller.py  # Executes TargetState via HA services
│
├── entity/                           # HA sensor + select entities
│   ├── sensor.py                     # 11 diagnostic sensor entities
│   └── select.py                     # Operating mode select entity
│
└── rules/                            # Default YAML rule packages
    ├── standard_rules.yaml           # Standard PV + battery + EV rules
    └── vehicle_rules.yaml            # Vehicle-specific rules
│
tests/
├── conftest.py                       # Shared test fixtures
├── test_models.py                    # Data model unit tests
├── test_condition_evaluator.py       # Condition evaluator unit tests
├── test_rule_engine.py               # Rule Engine unit tests (loader, resolver, engine)
├── test_decision_engine.py           # Decision Engine + ContextBuilder tests
└── test_forecast_fallback.py         # Fallback provider tests
```

---

## Rule Engine

Rules are YAML files.  No domain logic is hard-coded in Python.

### YAML rule schema

```yaml
name: "pv_surplus_charge_vehicle"
version: "1.0.0"
description: "Charge vehicle on PV surplus"
author: "ha-energy-manager"
priority: 65        # 0–100, higher = evaluated first
conditions:
  - field: "vehicle_connected"
    operator: "=="
    value: true
  - field: "remaining_pv_energy_kwh"
    operator: ">="
    field_ref: "vehicle_energy_needed_kwh"   # compare to another context field
result:
  wallbox_mode: "charge"
  wallbox_current_a: "auto"    # "auto" = engine computes from PV surplus
reason: "PV surplus is sufficient to charge the vehicle."
enabled: true
tags: ["vehicle", "pv", "surplus"]
```

### Supported condition operators

`==`, `!=`, `>`, `>=`, `<`, `<=`, `is_true`, `is_false`, `is_none`, `is_not_none`

### Conflict resolution strategy

1. Highest-priority rule wins on any conflicting action key.
2. Equal-priority conflict: first rule in evaluation order wins.
3. Non-conflicting action keys are merged from all matched rules.

All conflicts are fully documented in the `DecisionRecord`.

---

## Context fields (available in rule conditions)

| Field | Type | Description |
|---|---|---|
| `operating_mode` | str | Current mode (`auto`, `car_priority`, …) |
| `pv_power_w` | float | Current PV output in W |
| `remaining_pv_energy_kwh` | float | Expected remaining PV energy today (forecast) |
| `pv_forecast_uncertainty` | float | 0=certain, 1=unknown |
| `house_consumption_w` | float | Current house load in W |
| `grid_balance_w` | float | `pv_power_w - house_consumption_w` |
| `battery_soc_percent` | float | Battery SoC in % |
| `battery_energy_available_kwh` | float | Energy above min reserve |
| `battery_energy_needed_kwh` | float | Energy to reach max reserve |
| `vehicle_connected` | bool | Vehicle physically connected |
| `vehicle_ready_to_charge` | bool | Vehicle ready to accept charge |
| `vehicle_energy_needed_kwh` | float | Energy to reach target SoC |
| `vehicle_departure_minutes` | float | Minutes until departure |
| `current_price_per_kwh` | float | Current electricity price |
| `min_price_today` | float | Minimum price in forecast window |

---

## Operating Modes

| Mode | Description |
|---|---|
| `auto` | Fully automatic – engine selects optimal strategy |
| `car_priority` | Vehicle charging prioritised over battery |
| `battery_priority` | Battery storage prioritised over vehicle |
| `cost_optimization` | Charge at cheapest hours (requires price forecast) |
| `departure_mode` | Ensure target SoC before departure time |
| `conservative` | Prefer safety margins, avoid grid import |
| `manual` | Engine passive – no commands issued |

---

## Entities created

**Sensors:**
- Battery Mode, Battery Target Power
- Wallbox Mode, Wallbox Target Current, Wallbox Target Phases
- Grid Target Import
- Operating Mode
- Decision Explanation, Decision Detail (diagnostic)
- Rules Matched, Winning Rule

**Select:**
- Operating Mode (allows runtime mode switching)

---

## Running tests

```bash
pip install -r requirements_test.txt
pytest tests/ -v
```

---

## Adding a custom rule package

1. Create a YAML file following the rule schema above.
2. Place it in a custom directory (e.g. `/config/ha_energy_manager/rules/`).
3. Set the **Custom rules directory** option in the integration settings.
4. Reload the integration.

Custom rules are loaded **in addition** to the built-in packages.
They do not require any code changes.

---

## Adding a new forecast provider

1. Create a class implementing the `ForecastProvider` protocol in `forecast/`.
2. Register it in `coordinator.py`'s `_build_forecast_service()`.
3. Add a config key for the provider ID.

No changes to the Decision Engine or Rule Engine are required.

---

## Open TODOs

- `17-Entity-Modell.md`: Full entity list needs to be elaborated (SoC sensors, energy counters, Energy Score entity).
- Battery controller: Add configurable service mappings for inverter brands (SMA, Huawei, Fronius, Victron).
- Dashboard: Lovelace card for decision transparency visualisation.
- Energy Score: Daily score computation and textual evaluation.
- Phase switching: 1-/3-phase auto-switch logic with hysteresis.

---

## Specification

The fachliche specification is located in `copilot/`.  All implementation
decisions are derived from these documents.  The specification takes
precedence over all assumptions.
