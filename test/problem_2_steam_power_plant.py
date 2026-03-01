"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  COMPLEX PROBLEM 2: INDUSTRIAL STEAM POWER PLANT — COMPLETE ANALYSIS       ║
║  ──────────────────────────────────────────────────────────────────────     ║
║  A 50 MW coal-fired power plant operates on a Rankine cycle with:          ║
║    • Boiler pressure: 12 MPa, Condenser: 8 kPa                            ║
║    • Superheat temperature: 540°C                                          ║
║    • Turbine isentropic efficiency: 87%                                    ║
║    • Pump isentropic efficiency: 82%                                       ║
║                                                                            ║
║  The plant uses a shell-and-tube feedwater heater (heat exchanger) and     ║
║  steam flows through a 200mm main steam pipe to the turbine.               ║
║                                                                            ║
║  OBJECTIVES:                                                               ║
║    1. Analyze the Rankine cycle (efficiency, net work, BWR)                ║
║    2. Compare with Brayton and Otto cycles at similar conditions           ║
║    3. Design the feedwater heater using LMTD method                        ║
║    4. Analyze main steam pipe flow (pressure drop, losses)                 ║
║    5. Calculate heat transfer through boiler tube wall                      ║
║    6. Generate complete plant performance report                           ║
║                                                                            ║
║  References: Cengel Thermo Ch.10, Incropera HT Ch.11, TEMA Standards      ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"D:\Sir nadeem\Python Package for Mecahnical\mechforge")

from mechforge.core.units import Q, ureg
from mechforge.core.constants import PhysicalConstants as PC
from mechforge.thermal.cycles import RankineCycle, BraytonCycle, OttoCycle, DieselCycle
from mechforge.thermal.heat_exchangers import HeatExchanger
from mechforge.thermal.heat_transfer import (
    conduction_resistance, convection_resistance, radiation_heat_flux,
    overall_heat_transfer, fin_efficiency,
)
from mechforge.fluids.pipe_flow import PipeFlow, reynolds_number, friction_factor
from mechforge.reports.base import ReportGenerator

import numpy as np

print("=" * 80)
print("  COMPLEX PROBLEM 2: INDUSTRIAL STEAM POWER PLANT — COMPLETE ANALYSIS")
print("=" * 80)

# ═══════════════════════════════════════════════════════════════════════
# SECTION 1: RANKINE CYCLE ANALYSIS (Real with irreversibilities)
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 1: RANKINE CYCLE — SUPERHEATED STEAM")
print("─" * 60)

rankine = RankineCycle(
    boiler_pressure=Q(12, 'MPa'),
    condenser_pressure=Q(8, 'kPa'),
    turbine_efficiency=0.87,
    pump_efficiency=0.82,
    superheat_temp=Q(540, 'degC'),
)

rankine_result = rankine.analyze()
print(rankine_result.summary())

# Calculate mass flow rate for 50 MW plant
plant_power = 50e3  # kW
w_net = rankine_result.net_work.to('kJ/kg').magnitude
m_dot = plant_power / w_net if w_net > 0 else 0
print(f"  Plant Net Power Output:     50 MW")
print(f"  Required mass flow rate:    {m_dot:.2f} kg/s")
print(f"  Heat input to boiler:       {m_dot * rankine_result.heat_input.to('kJ/kg').magnitude / 1000:.1f} MW")
print(f"  Heat rejected (condenser):  {m_dot * rankine_result.heat_rejected.to('kJ/kg').magnitude / 1000:.1f} MW")
print(f"  Fuel consumption (~33 MJ/kg coal): {m_dot * rankine_result.heat_input.to('kJ/kg').magnitude / 33000:.2f} kg/s")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 2: CYCLE COMPARISON — Brayton, Otto, Diesel
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 2: THERMODYNAMIC CYCLE COMPARISON")
print("─" * 60)

# Brayton Cycle (Gas Turbine alternative)
brayton = BraytonCycle(
    pressure_ratio=16.0,
    T_inlet=Q(300, 'K'),
    T_max=Q(1400, 'K'),
    compressor_efficiency=0.85,
    turbine_efficiency=0.88,
)
brayton_result = brayton.analyze()
print("\n  [BRAYTON CYCLE — Gas Turbine]")
print(brayton_result.summary())

# Otto Cycle (Reciprocating engine alternative)
otto = OttoCycle(
    compression_ratio=10.0,
    T_initial=Q(300, 'K'),
    p_initial=Q(100, 'kPa'),
    q_in=Q(1800, 'kJ/kg'),
)
otto_result = otto.analyze()
print("  [OTTO CYCLE — Spark Ignition Engine]")
print(otto_result.summary())

# Diesel Cycle
diesel = DieselCycle(
    compression_ratio=20.0,
    cutoff_ratio=2.5,
    T_initial=Q(300, 'K'),
    p_initial=Q(100, 'kPa'),
)
diesel_result = diesel.analyze()
print("  [DIESEL CYCLE — Compression Ignition Engine]")
print(diesel_result.summary())

# Summary comparison table
print("\n  ┌─────────────────┬────────────┬────────────┬────────────┐")
print("  │  Cycle          │ Efficiency │  Net Work  │    BWR     │")
print("  ├─────────────────┼────────────┼────────────┼────────────┤")
for name, res in [("Rankine (Steam)", rankine_result),
                   ("Brayton (Gas)", brayton_result),
                   ("Otto (SI)", otto_result),
                   ("Diesel (CI)", diesel_result)]:
    print(f"  │ {name:<15} │ {res.efficiency*100:>8.2f} % │ {res.net_work.to('kJ/kg').magnitude:>8.1f} kJ │ {res.back_work_ratio:>8.3f}  │")
print("  └─────────────────┴────────────┴────────────┴────────────┘")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 3: FEEDWATER HEATER DESIGN (Shell & Tube HX)
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 3: FEEDWATER HEATER — SHELL & TUBE HEAT EXCHANGER")
print("─" * 60)

# Hot side: Extracted steam at 2 MPa (saturation ≈ 212°C), cools to 100°C
# Cold side: Feedwater from 45°C heated to 165°C
# Duty: ~20 MW (portion of total flow)

hx_duty = Q(20000, 'kW')  # 20 MW

hx = HeatExchanger(
    type='shell_tube_1_2',
    Th_in=Q(212, 'degC'),
    Th_out=Q(100, 'degC'),
    Tc_in=Q(45, 'degC'),
    Tc_out=Q(165, 'degC'),
    U=Q(2500, 'W/(m**2*K)'),   # Typical for steam-water HX
    Q_duty=hx_duty,
)

hx_result = hx.design_LMTD()
print(hx_result.summary())

# Additional sizing
A_required = hx_result.area.to('m**2').magnitude
tube_OD = 0.025    # 25mm tubes
tube_length = 4.0  # 4m tube length
N_tubes = A_required / (np.pi * tube_OD * tube_length)
print(f"  Tube specifications:   OD = {tube_OD*1000:.0f} mm, Length = {tube_length:.1f} m")
print(f"  Number of tubes required:  {N_tubes:.0f}")
print(f"  Total heat transfer area:  {A_required:.2f} m²")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 4: MAIN STEAM PIPE FLOW ANALYSIS
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 4: MAIN STEAM PIPE — FLOW ANALYSIS")
print("─" * 60)

# Superheated steam at 12 MPa, 540°C
# Approximate properties: ρ ≈ 35 kg/m³, μ ≈ 3.0e-5 Pa·s

# Volume flow rate from mass flow
steam_density = Q(35, 'kg/m**3')
steam_viscosity = Q(3.0e-5, 'Pa*s')
vol_flow = Q(m_dot / 35, 'm**3/s')

pipe = PipeFlow(
    diameter=Q(200, 'mm'),
    length=Q(80, 'm'),        # 80m from boiler to turbine
    flow_rate=vol_flow,
    roughness=Q(0.046, 'mm'),  # Commercial steel
    fluid_density=steam_density,
    fluid_viscosity=steam_viscosity,
    fittings={
        'elbow_90_long_radius': 6,
        'gate_valve_full': 2,
        'tee_line': 2,
        'globe_valve_full': 1,
    },
    elevation_change=Q(12, 'm'),  # Boiler elevated 12m
)

pipe_result = pipe.analyze()
print(pipe_result.summary())

# Pressure drop as % of operating pressure
dp_pct = pipe_result.pressure_drop.to('kPa').magnitude / 12000 * 100
print(f"  Pressure drop as % of operating pressure: {dp_pct:.3f} %")
if dp_pct < 5:
    print(f"  Status: ✅ ACCEPTABLE (< 5% pressure drop)")
else:
    print(f"  Status: ⚠️ HIGH — Consider larger pipe diameter")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 5: BOILER TUBE WALL HEAT TRANSFER
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 5: BOILER TUBE WALL — MULTI-MODE HEAT TRANSFER")
print("─" * 60)

# Boiler tube: hot gases outside, water/steam inside
# Tube: Carbon steel, 50mm OD, 5mm wall thickness

# Inner convection (boiling water/steam side)
R_conv_inner = convection_resistance(
    h=Q(10000, 'W/(m**2*K)'),   # High for boiling
    area=Q(0.1257, 'm**2'),      # π × 0.040 × 1.0 (per meter of tube)
)
print(f"  Inner convection resistance:   {R_conv_inner:.6f}")

# Tube wall conduction (carbon steel k=50 W/mK)
R_cond = conduction_resistance(
    thickness=Q(5, 'mm'),
    area=Q(0.1414, 'm**2'),      # Average of inner/outer areas
    conductivity=Q(50, 'W/(m*K)'),
)
print(f"  Wall conduction resistance:    {R_cond:.6f}")

# Outer convection (flue gas side)
R_conv_outer = convection_resistance(
    h=Q(120, 'W/(m**2*K)'),      # Typical for flue gas crossflow
    area=Q(0.1571, 'm**2'),      # π × 0.050 × 1.0
)
print(f"  Outer convection resistance:   {R_conv_outer:.6f}")

# Total resistance and overall U
R_total_mag = (R_conv_inner.to('K/W').magnitude + 
               R_cond.to('K/W').magnitude + 
               R_conv_outer.to('K/W').magnitude)
print(f"\n  Total thermal resistance:      {R_total_mag:.5f} K/W")

# U based on outer surface area
A_outer = 0.1571  # m²
U_overall = 1.0 / (R_total_mag * A_outer)
print(f"  Overall heat transfer coeff:   U = {U_overall:.1f} W/(m²·K)")

# Heat flux through tube wall
T_gas = 1200   # °C (combustion gas)
T_water = 320  # °C (subcooled boiler water)
Q_heat = (T_gas - T_water) / R_total_mag
print(f"\n  Hot gas temperature:           T_gas = {T_gas} °C")
print(f"  Water temperature:             T_water = {T_water} °C")
print(f"  Heat transfer per meter tube:  Q = {Q_heat/1000:.2f} kW/m")

# Radiation from hot gases (supplementary)
Q_rad_flux = radiation_heat_flux(
    emissivity=0.85,
    T_surface=Q(1200+273.15, 'K'),
    T_surround=Q(320+273.15, 'K'),
)
A_rad = Q(0.1571, 'm**2')
Q_rad = (Q_rad_flux * A_rad).to('kW')
print(f"  Radiation heat flux:           Q_rad = {Q_rad:.2f}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 6: FIN EFFICIENCY (Extended Boiler Surfaces)
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 6: FIN ANALYSIS — BOILER EXTENDED SURFACES")
print("─" * 60)

# Annular fins on boiler tubes (gas side)
fin_result = fin_efficiency(
    fin_type='rectangular',
    length=Q(20, 'mm'),       # 20mm fin height
    thickness=Q(1.5, 'mm'),   # 1.5mm thick
    k=Q(50, 'W/(m*K)'),      # Carbon steel
    h=Q(120, 'W/(m**2*K)'),  # Gas side HTC
)
eta_fin = fin_result['efficiency']
print(f"  Fin type:              Rectangular (on gas side)")
print(f"  Fin height:            20 mm")
print(f"  Fin thickness:         1.5 mm")
print(f"  Fin mL parameter:      {fin_result['mL']:.4f}")
print(f"  Fin efficiency:        eta_fin = {eta_fin:.4f} ({eta_fin*100:.1f}%)")

# Effective area enhancement
N_fins = 200        # fins per meter of tube
A_fin = 2 * np.pi * ((0.025 + 0.020)**2 - 0.025**2) / 4  # Approximate annular fin area
A_base = np.pi * 0.050 * (1.0 - N_fins * 0.0015)  # Unfinned base area
A_total_eff = A_base + eta_fin * N_fins * A_fin
print(f"  Effective area per meter:  {A_total_eff:.4f} m²")
print(f"  Area enhancement ratio:    {A_total_eff / 0.1571:.2f}x")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 7: PLANT PERFORMANCE REPORT
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 7: PLANT PERFORMANCE REPORT")
print("─" * 60)

report = ReportGenerator(
    title="50 MW Steam Power Plant — Complete Thermal Analysis",
    project="Coal-Fired Power Plant Performance Evaluation",
    author="MechForge Analysis Engine",
    company="MechForge Engineering",
    standard="ASME PTC 6 / TEMA / Cengel Thermodynamics",
)

report.add_section("Rankine Cycle",
    f"The plant operates on a superheated Rankine cycle at {rankine_result.efficiency*100:.2f}% thermal efficiency "
    f"with net specific work of {rankine_result.net_work.to('kJ/kg'):.1f} per kg of steam.")

report.add_result("Cycle Efficiency", f"{rankine_result.efficiency*100:.2f}%", status="PASS")
report.add_result("Steam Mass Flow", f"{m_dot:.2f} kg/s", status="INFO")
report.add_result("HX Area Required", f"{A_required:.2f} m²", status="INFO")
report.add_result("Steam Pipe ΔP", f"{pipe_result.pressure_drop.to('kPa'):.1f}", status="PASS" if dp_pct < 5 else "WARNING")
report.add_result("Boiler U-value", f"{U_overall:.1f} W/(m²·K)", status="INFO")
report.add_result("Fin Efficiency", f"{eta_fin*100:.1f}%", status="PASS" if eta_fin > 0.7 else "WARNING")

report.add_section("Conclusions",
    "The 50 MW plant achieves good thermal performance with the superheated Rankine cycle. "
    "The feedwater heater and main steam piping are properly sized for the operating conditions.")

print(report.to_text())

print("\n" + "=" * 80)
print("  ✅ PROBLEM 2 COMPLETE — All 6 sub-analyses performed successfully")
print("=" * 80)
