"""Constants for the HA Energy Manager integration."""

from __future__ import annotations

DOMAIN = "ha_energy_manager"
PLATFORMS: list[str] = ["sensor", "select"]

DEFAULT_SCAN_INTERVAL = 60  # seconds

# ── Coordinator key ────────────────────────────────────────────────────────────
COORDINATOR = "coordinator"

# ── Config / Options keys ──────────────────────────────────────────────────────
CONF_UPDATE_INTERVAL = "update_interval"
CONF_OPERATING_MODE = "operating_mode"
CONF_RULES_DIR = "rules_dir"

# PV
CONF_PV_POWER_ENTITY = "pv_power_entity"
CONF_PV_ENERGY_TODAY_ENTITY = "pv_energy_today_entity"

# Grid
CONF_GRID_IMPORT_ENTITY = "grid_import_entity"
CONF_GRID_EXPORT_ENTITY = "grid_export_entity"
CONF_GRID_PRICE_ENTITY = "grid_price_entity"
CONF_GRID_MAX_IMPORT_W = "grid_max_import_w"

# House
CONF_HOUSE_CONSUMPTION_ENTITY = "house_consumption_entity"

# Battery
CONF_BATTERY_SOC_ENTITY = "battery_soc_entity"
CONF_BATTERY_CAPACITY_KWH = "battery_capacity_kwh"
CONF_BATTERY_MAX_CHARGE_KW = "battery_max_charge_kw"
CONF_BATTERY_MAX_DISCHARGE_KW = "battery_max_discharge_kw"
CONF_BATTERY_EFFICIENCY = "battery_efficiency"
CONF_BATTERY_MIN_RESERVE_PERCENT = "battery_min_reserve_percent"
CONF_BATTERY_MAX_RESERVE_PERCENT = "battery_max_reserve_percent"

# Vehicle
CONF_VEHICLE_CONNECTED_ENTITY = "vehicle_connected_entity"
CONF_VEHICLE_READY_ENTITY = "vehicle_ready_entity"
CONF_VEHICLE_SOC_ENTITY = "vehicle_soc_entity"
CONF_VEHICLE_TARGET_SOC_ENTITY = "vehicle_target_soc_entity"
CONF_VEHICLE_DEPARTURE_TIME_ENTITY = "vehicle_departure_time_entity"
CONF_VEHICLE_MAX_CURRENT_A = "vehicle_max_current_a"
CONF_VEHICLE_MIN_CURRENT_A = "vehicle_min_current_a"
CONF_VEHICLE_CAPACITY_KWH = "vehicle_capacity_kwh"
CONF_VEHICLE_PHASES = "vehicle_phases"

# Wallbox
CONF_WALLBOX_CURRENT_ENTITY = "wallbox_current_entity"
CONF_WALLBOX_SWITCH_ENTITY = "wallbox_switch_entity"
CONF_WALLBOX_PHASES_ENTITY = "wallbox_phases_entity"

# Forecast provider
CONF_FORECAST_PROVIDER = "forecast_provider"
CONF_SOLCAST_API_KEY = "solcast_api_key"
CONF_SOLCAST_RESOURCE_ID = "solcast_resource_id"
CONF_FORECAST_SOLAR_LAT = "forecast_solar_lat"
CONF_FORECAST_SOLAR_LON = "forecast_solar_lon"
CONF_FORECAST_SOLAR_DEC = "forecast_solar_dec"
CONF_FORECAST_SOLAR_AZ = "forecast_solar_az"
CONF_FORECAST_SOLAR_KWP = "forecast_solar_kwp"

# Controller
CONF_CONTROLLER_TYPE = "controller_type"

# ── Forecast providers ─────────────────────────────────────────────────────────
FORECAST_PROVIDER_NONE = "none"
FORECAST_PROVIDER_SOLCAST = "solcast"
FORECAST_PROVIDER_FORECAST_SOLAR = "forecast_solar"

FORECAST_PROVIDERS: list[str] = [
    FORECAST_PROVIDER_NONE,
    FORECAST_PROVIDER_SOLCAST,
    FORECAST_PROVIDER_FORECAST_SOLAR,
]

# ── Controller types ───────────────────────────────────────────────────────────
CONTROLLER_TYPE_HA_SERVICES = "ha_services"

CONTROLLER_TYPES: list[str] = [
    CONTROLLER_TYPE_HA_SERVICES,
]

# ── Operating modes ────────────────────────────────────────────────────────────
OPERATING_MODE_AUTO = "auto"
OPERATING_MODE_CAR_PRIORITY = "car_priority"
OPERATING_MODE_BATTERY_PRIORITY = "battery_priority"
OPERATING_MODE_COST_OPTIMIZATION = "cost_optimization"
OPERATING_MODE_DEPARTURE_MODE = "departure_mode"
OPERATING_MODE_CONSERVATIVE = "conservative"
OPERATING_MODE_MANUAL = "manual"

OPERATING_MODES: list[str] = [
    OPERATING_MODE_AUTO,
    OPERATING_MODE_CAR_PRIORITY,
    OPERATING_MODE_BATTERY_PRIORITY,
    OPERATING_MODE_COST_OPTIMIZATION,
    OPERATING_MODE_DEPARTURE_MODE,
    OPERATING_MODE_CONSERVATIVE,
    OPERATING_MODE_MANUAL,
]

# ── Default values ─────────────────────────────────────────────────────────────
DEFAULT_BATTERY_EFFICIENCY = 0.95
DEFAULT_BATTERY_MIN_RESERVE_PERCENT = 10.0
DEFAULT_BATTERY_MAX_RESERVE_PERCENT = 100.0
DEFAULT_VEHICLE_MIN_CURRENT_A = 6.0
DEFAULT_VEHICLE_MAX_CURRENT_A = 16.0
DEFAULT_VEHICLE_PHASES = "3"
DEFAULT_GRID_MAX_IMPORT_W = 11000.0

# ── Voltage for power/current calculations ────────────────────────────────────
GRID_VOLTAGE_V = 230.0
