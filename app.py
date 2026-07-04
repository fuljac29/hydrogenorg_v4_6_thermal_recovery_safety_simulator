
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from modules.thermal_safety import ThermalSafetyInputs, calculate_thermal_safety, interpretation

st.set_page_config(page_title="HydrogenOrg V4.6 Thermal Recovery & Safety Simulator", page_icon="🛡️", layout="wide")

st.title("HydrogenOrg V4.6 — Thermal Recovery & Safety Simulator")
st.subheader("Integrated Engineering Phase — Module 6")
st.info("This module estimates heat recovery, water-cooled magnet and wall cooling, thermal runaway risk, gas safety, pressure safety and emergency readiness.")

with st.expander("Engineering architecture", expanded=True):
    st.markdown("""
**V4.4 + V4.5 heat streams → heat exchanger → steam preheating / desalination support → cooling water loop → safety monitoring → emergency purge / shutdown**

This module checks whether the integrated system can recover useful heat while keeping magnets, reactor walls, gas separation and pressure systems within a safer conceptual operating window.
""")

with st.sidebar:
    st.header("V4.6 Scenario Builder")

    st.subheader("Inputs from V4.4 / V4.5")
    reactor_net = st.slider("V4.4 net reactor energy (kWh/day)", 0, 50000, 5948, 50)
    reactor_heat = st.slider("V4.4 recoverable reactor heat (kWh/day)", 0, 50000, 4300, 50)
    separation_heat = st.slider("V4.5 recoverable separation heat (kWh/day)", 0, 20000, 180, 10)
    condensation_heat = st.slider("V4.5 condensation heat (kWh/day)", 0, 20000, 120, 10)
    h2 = st.slider("Separated H₂ from V4.5 (kg/day)", 0.0, 5000.0, 162.7, 0.5)
    o2 = st.slider("Separated O₂ from V4.5 (kg/day)", 0.0, 40000.0, 1242.2, 1.0)
    argon_makeup = st.slider("Argon makeup from V4.5 (Nm³/day)", 0.0, 5000.0, 437.2, 1.0)
    h2o2_risk = st.slider("H₂/O₂ risk from V4.5 (%)", 0, 100, 20, 1)
    gas_loop_safety = st.slider("V4.5 gas loop safety score (%)", 0, 100, 79, 1)

    st.subheader("Cooling and heat recovery")
    magnet_heat = st.slider("Magnet heat load (kWh/day)", 0, 10000, 850, 10)
    wall_heat = st.slider("Reactor wall heat load (kWh/day)", 0, 20000, 1600, 10)
    exhaust_heat = st.slider("Hot exhaust / outlet heat load (kWh/day)", 0, 20000, 2200, 10)
    water_flow = st.slider("Process cooling water flow (L/min)", 1.0, 2000.0, 180.0, 1.0)
    water_in = st.slider("Cooling water inlet temperature (°C)", 5, 80, 25, 1)
    water_out = st.slider("Cooling water outlet temperature (°C)", 10, 95, 52, 1)
    magnet_limit = st.slider("Magnet thermal limit (°C)", 40, 180, 80, 1)
    wall_limit = st.slider("Reactor wall limit signal (°C)", 100, 1200, 650, 10)
    hx_eff = st.slider("Heat exchanger efficiency (%)", 0, 95, 72, 1)
    steam_preheat_recovery = st.slider("Recovered heat to steam preheating (%)", 0, 100, 62, 1)

    st.subheader("Safety systems")
    pressure_risk = st.slider("Pressure risk from V4.3/V4.4 (%)", 0, 100, 38, 1)
    plasma_instability = st.slider("Plasma instability from V4.4 (%)", 0, 100, 18, 1)
    recombination_risk = st.slider("Recombination risk from V4.4 (%)", 0, 100, 16, 1)
    sensors = st.slider("Sensor coverage (%)", 0, 100, 82, 1)
    purge_ready = st.slider("Emergency purge readiness (%)", 0, 100, 84, 1)
    shutdown_ready = st.slider("Emergency shutdown readiness (%)", 0, 100, 80, 1)
    containment = st.slider("Pressure containment readiness (%)", 0, 100, 78, 1)

inputs = ThermalSafetyInputs(
    reactor_net, reactor_heat, separation_heat, condensation_heat, h2, o2, argon_makeup,
    h2o2_risk, gas_loop_safety, magnet_heat, wall_heat, exhaust_heat, water_flow, water_in,
    water_out, magnet_limit, wall_limit, hx_eff, steam_preheat_recovery, pressure_risk,
    plasma_instability, recombination_risk, sensors, purge_ready, shutdown_ready, containment
)

r = calculate_thermal_safety(inputs)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Recovered heat", f"{r['recovered_heat_kwh_day']:.0f} kWh/day", f"{r['thermal_recovery_score']:.0f}/100 recovery")
c2.metric("Heat to steam", f"{r['heat_to_steam_preheat_kwh_day']:.0f} kWh/day", "preheating support")
c3.metric("Cooling capacity", f"{r['cooling_capacity_kwh_day']:.0f} kWh/day", f"{r['magnet_cooling_score']:.0f}/100 magnet")
c4.metric("Safety score", f"{r['overall_safety_score']:.0f}/100", "thermal + gas + pressure")
c5.metric("Process score", f"{r['process_score']:.0f}/100", "V4.6 signal")

c6, c7, c8, c9 = st.columns(4)
c6.metric("Thermal runaway risk", f"{r['thermal_runaway_risk_pct']:.0f}%", "cooling risk")
c7.metric("Gas safety risk", f"{r['gas_safety_risk_pct']:.0f}%", "H₂/O₂ + purge")
c8.metric("Pressure safety risk", f"{r['pressure_safety_risk_pct']:.0f}%", "containment")
c9.metric("Magnet margin", f"{r['magnet_temp_margin_c']:.0f} °C", "thermal limit margin")

tabs = st.tabs([
    "Overview",
    "Heat recovery",
    "Cooling loop",
    "Safety risks",
    "Emergency systems",
    "Downstream export",
    "Validation roadmap"
])

with tabs[0]:
    st.header("Thermal recovery and safety concept")
    st.markdown("""
This V4.6 module checks whether the reactor and gas loop can recover useful heat while staying inside a safer conceptual operating window.

The key idea is:

**recover heat first, but never at the expense of magnet cooling, wall safety, H₂/O₂ safety or pressure containment.**
""")
    st.success(interpretation(r))

with tabs[1]:
    st.header("Heat recovery")
    df = pd.DataFrame({
        "Metric": [
            "Total heat load",
            "Recovered heat",
            "Heat to steam preheating",
            "Heat to desalination support",
            "Heat to waste",
            "Thermal recovery score",
        ],
        "Value": [
            f"{r['total_heat_load_kwh_day']:.1f} kWh/day",
            f"{r['recovered_heat_kwh_day']:.1f} kWh/day",
            f"{r['heat_to_steam_preheat_kwh_day']:.1f} kWh/day",
            f"{r['heat_to_desalination_kwh_day']:.1f} kWh/day",
            f"{r['heat_to_waste_kwh_day']:.1f} kWh/day",
            f"{r['thermal_recovery_score']:.1f}/100",
        ]
    })
    st.dataframe(df, use_container_width=True)

    chart = pd.DataFrame({
        "Heat stream": ["Steam preheat", "Desalination", "Waste"],
        "kWh/day": [r["heat_to_steam_preheat_kwh_day"], r["heat_to_desalination_kwh_day"], r["heat_to_waste_kwh_day"]]
    })
    fig, ax = plt.subplots()
    ax.bar(chart["Heat stream"], chart["kWh/day"])
    ax.set_ylabel("kWh/day")
    ax.set_title("Recovered heat allocation")
    st.pyplot(fig)

with tabs[2]:
    st.header("Cooling loop")
    st.dataframe(pd.DataFrame({
        "Metric": [
            "Process cooling water flow",
            "Cooling water inlet",
            "Cooling water outlet",
            "Water mass flow",
            "Cooling capacity",
            "Magnet temperature margin",
            "Magnet cooling score",
            "Wall cooling score",
        ],
        "Value": [
            f"{water_flow:.1f} L/min",
            f"{water_in:.1f} °C",
            f"{water_out:.1f} °C",
            f"{r['water_flow_kg_day']:.1f} kg/day",
            f"{r['cooling_capacity_kwh_day']:.1f} kWh/day",
            f"{r['magnet_temp_margin_c']:.1f} °C",
            f"{r['magnet_cooling_score']:.1f}/100",
            f"{r['wall_cooling_score']:.1f}/100",
        ]
    }), use_container_width=True)

with tabs[3]:
    st.header("Safety risks")
    df = pd.DataFrame({
        "Risk": ["Thermal runaway", "Gas safety", "Pressure safety", "Argon loop penalty"],
        "Signal": [r["thermal_runaway_risk_pct"], r["gas_safety_risk_pct"], r["pressure_safety_risk_pct"], r["argon_loop_penalty_pct"]],
    })
    st.dataframe(df, use_container_width=True)
    fig, ax = plt.subplots()
    ax.bar(df["Risk"], df["Signal"])
    ax.set_ylim(0, 100)
    ax.set_ylabel("Risk signal (%)")
    ax.set_title("V4.6 safety risks")
    plt.xticks(rotation=20, ha="right")
    st.pyplot(fig)

with tabs[4]:
    st.header("Emergency systems")
    st.dataframe(pd.DataFrame({
        "System": ["Sensor coverage", "Emergency purge readiness", "Emergency shutdown readiness", "Pressure containment readiness", "Overall safety score"],
        "Value": [
            f"{sensors:.1f}%",
            f"{purge_ready:.1f}%",
            f"{shutdown_ready:.1f}%",
            f"{containment:.1f}%",
            f"{r['overall_safety_score']:.1f}/100",
        ]
    }), use_container_width=True)

with tabs[5]:
    st.header("Export data for V4.7")
    st.json({
        "module": "V4.6 Thermal Recovery & Safety Simulator",
        "recovered_heat_kwh_day": round(r["recovered_heat_kwh_day"], 2),
        "heat_to_steam_preheat_kwh_day": round(r["heat_to_steam_preheat_kwh_day"], 2),
        "heat_to_desalination_kwh_day": round(r["heat_to_desalination_kwh_day"], 2),
        "cooling_capacity_kwh_day": round(r["cooling_capacity_kwh_day"], 2),
        "magnet_cooling_score": round(r["magnet_cooling_score"], 1),
        "wall_cooling_score": round(r["wall_cooling_score"], 1),
        "thermal_runaway_risk_pct": round(r["thermal_runaway_risk_pct"], 1),
        "gas_safety_risk_pct": round(r["gas_safety_risk_pct"], 1),
        "pressure_safety_risk_pct": round(r["pressure_safety_risk_pct"], 1),
        "overall_safety_score": round(r["overall_safety_score"], 1),
        "thermal_recovery_score": round(r["thermal_recovery_score"], 1),
        "process_score": round(r["process_score"], 1),
    })
    st.caption("These values are intended to feed V4.7 Integrated System Balance Simulator.")

with tabs[6]:
    st.header("Validation roadmap")
    st.markdown("""
### Key validation needs

1. Real reactor wall and outlet temperatures.  
2. Magnet temperature under continuous and pulsed operation.  
3. Cooling water flow, inlet/outlet temperature and heat-transfer coefficient.  
4. Heat exchanger efficiency and fouling behavior.  
5. H₂/O₂ gas detection and purge response time.  
6. Pressure containment and relief valve behavior.  
7. Emergency shutdown logic and fail-safe controls.  
8. Independent safety review before any industrial-performance claim.  
""")

st.markdown("---")
st.caption("HydrogenOrg V4.6 is a conceptual engineering simulator. It does not represent certified industrial safety-design data.")
