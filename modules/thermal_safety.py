
from dataclasses import dataclass
from typing import Dict

@dataclass
class ThermalSafetyInputs:
    # Inputs from V4.4 and V4.5
    reactor_net_energy_kwh_day: float
    reactor_recoverable_heat_kwh_day: float
    separation_recoverable_heat_kwh_day: float
    condensation_heat_kwh_day: float
    separated_h2_kg_day: float
    separated_o2_kg_day: float
    argon_makeup_nm3_day: float
    h2_o2_risk_pct: float
    gas_loop_safety_score_pct: float

    # Cooling and thermal recovery
    magnet_heat_load_kwh_day: float
    wall_heat_load_kwh_day: float
    exhaust_heat_load_kwh_day: float
    process_water_flow_l_min: float
    cooling_water_inlet_c: float
    cooling_water_outlet_c: float
    magnet_thermal_limit_c: float
    reactor_wall_limit_c: float
    heat_exchanger_efficiency_pct: float
    steam_preheat_recovery_pct: float

    # Safety systems
    pressure_risk_pct: float
    plasma_instability_pct: float
    recombination_risk_pct: float
    sensor_coverage_pct: float
    emergency_purge_readiness_pct: float
    emergency_shutdown_readiness_pct: float
    containment_readiness_pct: float


def clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))


def calculate_thermal_safety(i: ThermalSafetyInputs) -> Dict[str, float]:
    hx = clamp(i.heat_exchanger_efficiency_pct) / 100.0
    steam_rec = clamp(i.steam_preheat_recovery_pct) / 100.0

    total_heat_load = (
        max(0.0, i.reactor_recoverable_heat_kwh_day)
        + max(0.0, i.separation_recoverable_heat_kwh_day)
        + max(0.0, i.condensation_heat_kwh_day)
        + max(0.0, i.magnet_heat_load_kwh_day)
        + max(0.0, i.wall_heat_load_kwh_day)
        + max(0.0, i.exhaust_heat_load_kwh_day)
    )

    recovered_heat = total_heat_load * hx
    heat_to_steam_preheat = recovered_heat * steam_rec
    heat_to_desalination = recovered_heat * max(0.0, 1.0 - steam_rec) * 0.55
    heat_to_waste = max(0.0, total_heat_load - recovered_heat)

    # Cooling water capacity from process water cooling loop.
    delta_t = max(0.0, i.cooling_water_outlet_c - i.cooling_water_inlet_c)
    water_flow_kg_day = i.process_water_flow_l_min * 60.0 * 24.0
    cooling_capacity_kwh_day = water_flow_kg_day * 4.18 * delta_t / 3600.0

    magnet_temp_margin_c = i.magnet_thermal_limit_c - i.cooling_water_outlet_c
    wall_temp_signal = max(0.0, i.reactor_wall_limit_c - (i.cooling_water_outlet_c + i.wall_heat_load_kwh_day / max(i.process_water_flow_l_min, 0.1) * 0.02))

    magnet_cooling_score = clamp(
        cooling_capacity_kwh_day / max(i.magnet_heat_load_kwh_day, 0.001) * 45.0
        + max(0.0, magnet_temp_margin_c) * 0.65
        + min(100.0, i.process_water_flow_l_min / 50.0 * 20.0)
    )

    wall_cooling_score = clamp(
        cooling_capacity_kwh_day / max(i.wall_heat_load_kwh_day, 0.001) * 38.0
        + wall_temp_signal * 0.12
        + (100.0 - i.plasma_instability_pct) * 0.22
    )

    thermal_recovery_score = clamp(
        hx * 100.0 * 0.40
        + steam_rec * 100.0 * 0.25
        + min(100.0, recovered_heat / max(total_heat_load, 1.0) * 100.0) * 0.20
        + min(100.0, heat_to_steam_preheat / max(i.reactor_net_energy_kwh_day, 1.0) * 600.0) * 0.15
    )

    thermal_runaway_risk = clamp(
        (100.0 - magnet_cooling_score) * 0.25
        + (100.0 - wall_cooling_score) * 0.25
        + i.plasma_instability_pct * 0.22
        + max(0.0, -magnet_temp_margin_c) * 2.0
        + max(0.0, i.cooling_water_outlet_c - 75.0) * 0.75
    )

    gas_safety_risk = clamp(
        i.h2_o2_risk_pct * 0.35
        + i.recombination_risk_pct * 0.25
        + (100.0 - i.emergency_purge_readiness_pct) * 0.18
        + (100.0 - i.sensor_coverage_pct) * 0.12
        + min(100.0, i.separated_h2_kg_day / 5.0) * 0.10
    )

    pressure_safety_risk = clamp(
        i.pressure_risk_pct * 0.42
        + (100.0 - i.containment_readiness_pct) * 0.24
        + (100.0 - i.emergency_shutdown_readiness_pct) * 0.22
        + i.plasma_instability_pct * 0.12
    )

    argon_loop_penalty = clamp(i.argon_makeup_nm3_day / 10.0)

    overall_safety_score = clamp(
        (100.0 - thermal_runaway_risk) * 0.24
        + (100.0 - gas_safety_risk) * 0.22
        + (100.0 - pressure_safety_risk) * 0.20
        + i.sensor_coverage_pct * 0.14
        + i.emergency_purge_readiness_pct * 0.10
        + i.emergency_shutdown_readiness_pct * 0.10
    )

    integration_score = clamp(
        thermal_recovery_score * 0.30
        + magnet_cooling_score * 0.18
        + wall_cooling_score * 0.16
        + overall_safety_score * 0.24
        + (100.0 - min(100.0, argon_loop_penalty)) * 0.12
    )

    process_score = clamp(
        integration_score * 0.45
        + thermal_recovery_score * 0.20
        + overall_safety_score * 0.25
        + min(100.0, heat_to_steam_preheat / max(i.reactor_net_energy_kwh_day, 1.0) * 500.0) * 0.10
    )

    return {
        "total_heat_load_kwh_day": total_heat_load,
        "recovered_heat_kwh_day": recovered_heat,
        "heat_to_steam_preheat_kwh_day": heat_to_steam_preheat,
        "heat_to_desalination_kwh_day": heat_to_desalination,
        "heat_to_waste_kwh_day": heat_to_waste,
        "cooling_capacity_kwh_day": cooling_capacity_kwh_day,
        "water_flow_kg_day": water_flow_kg_day,
        "magnet_temp_margin_c": magnet_temp_margin_c,
        "wall_temp_signal_c": wall_temp_signal,
        "magnet_cooling_score": magnet_cooling_score,
        "wall_cooling_score": wall_cooling_score,
        "thermal_recovery_score": thermal_recovery_score,
        "thermal_runaway_risk_pct": thermal_runaway_risk,
        "gas_safety_risk_pct": gas_safety_risk,
        "pressure_safety_risk_pct": pressure_safety_risk,
        "argon_loop_penalty_pct": argon_loop_penalty,
        "overall_safety_score": overall_safety_score,
        "integration_score": integration_score,
        "process_score": process_score,
    }


def interpretation(r: Dict[str, float]) -> str:
    if r["process_score"] >= 80 and r["overall_safety_score"] >= 78:
        return "Strong thermal recovery and safety scenario. Heat recovery, cooling capacity, emergency readiness and integration signals are aligned for system-level balance."
    if r["thermal_runaway_risk_pct"] > 60:
        return "Thermal runaway risk is too high. Improve cooling water flow, heat exchanger efficiency, wall cooling or plasma stability."
    if r["gas_safety_risk_pct"] > 55:
        return "Gas safety risk is high. Improve purge readiness, H2/O2 monitoring and recombination control."
    if r["pressure_safety_risk_pct"] > 55:
        return "Pressure safety risk is high. Improve containment, emergency shutdown and pressure operating window."
    if r["thermal_recovery_score"] < 60:
        return "Thermal recovery is not yet strong. Increase heat exchanger efficiency or recover more heat to steam preheating and desalination."
    return "Promising thermal recovery and safety scenario. Optimize cooling, emergency readiness, heat reuse and pressure/gas safety before final system integration."
