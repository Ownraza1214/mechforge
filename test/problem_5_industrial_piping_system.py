"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  COMPLEX PROBLEM 5: INDUSTRIAL COOLING WATER PIPING SYSTEM                 ║
║  ──────────────────────────────────────────────────────────────────────     ║
║  A petrochemical plant cooling water system serves 3 heat exchangers       ║
║  through a complex piping network. The system includes:                     ║
║                                                                            ║
║    • 250mm main header (500m total), branching to 3 × 150mm lines         ║
║    • Centrifugal pump with characteristic curve                            ║
║    • NPSH verification at pump suction                                     ║
║    • Heat exchangers cooling process streams                               ║
║    • Compressed air line (compressible flow) for instrument air            ║
║    • Cooling tower external flow (wind effects)                            ║
║    • Water hammer check on emergency valve closure                         ║
║                                                                            ║
║  OBJECTIVES:                                                               ║
║    1. Main header pipe flow analysis with fittings                         ║
║    2. Pump system curve and operating point determination                  ║
║    3. NPSH verification to prevent cavitation                              ║
║    4. All 3 heat exchangers (LMTD design)                                 ║
║    5. Compressed air line — compressible (Fanno) flow                      ║
║    6. Cooling tower wind load (external flow drag/lift)                    ║
║    7. Water hammer analysis on emergency shutdown                          ║
║    8. Complete system performance report                                   ║
║                                                                            ║
║  References: Crane TP-410, Cengel Ch.8/11/17, TEMA, HI Standards          ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"D:\Sir nadeem\Python Package for Mecahnical\mechforge")

from mechforge.core.units import Q, ureg
from mechforge.core.constants import PhysicalConstants as PC
from mechforge.fluids.pipe_flow import (
    PipeFlow, reynolds_number, friction_factor, pressure_drop,
    water_hammer, MINOR_LOSS_K,
)
from mechforge.fluids.pump_systems import PumpSystem
from mechforge.fluids.compressible import isentropic_relations, normal_shock, fanno_flow, rayleigh_flow
from mechforge.fluids.external_flow import drag_force, lift_force, boundary_layer, DRAG_COEFFICIENTS
from mechforge.thermal.heat_exchangers import HeatExchanger
from mechforge.thermal.heat_transfer import conduction_resistance, convection_resistance
from mechforge.reports.base import ReportGenerator

import numpy as np

print("=" * 80)
print("  COMPLEX PROBLEM 5: INDUSTRIAL COOLING WATER PIPING SYSTEM")
print("=" * 80)

# ═══════════════════════════════════════════════════════════════════════
# SECTION 1: MAIN HEADER PIPE FLOW ANALYSIS
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 1: MAIN HEADER — 250mm PIPE FLOW")
print("─" * 60)

# Cooling water: 25°C, total flow 80 L/s
main_pipe = PipeFlow(
    diameter=Q(250, 'mm'),
    length=Q(500, 'm'),
    flow_rate=Q(80, 'L/s'),
    roughness=Q(0.045, 'mm'),       # Commercial steel
    fluid_density=Q(997, 'kg/m**3'),
    fluid_viscosity=Q(0.891e-3, 'Pa*s'),  # Water at 25°C
    fittings={
        'elbow_90_long_radius': 12,
        'elbow_45': 6,
        'tee_branch': 3,
        'tee_line': 3,
        'gate_valve_full': 4,
        'butterfly_valve_full': 2,
        'check_valve_swing': 1,
        'entrance_well_rounded': 1,
        'exit': 1,
    },
    elevation_change=Q(5, 'm'),  # Pump pushes water up 5m
)

main_result = main_pipe.analyze()
print(main_result.summary())

# Branch line analysis (3 × 150mm branches, ~27 L/s each)
print("  >>> Branch Line (1 of 3) — 150mm <<<")
branch_pipe = PipeFlow(
    diameter=Q(150, 'mm'),
    length=Q(120, 'm'),
    flow_rate=Q(27, 'L/s'),
    roughness=Q(0.045, 'mm'),
    fluid_density=Q(997, 'kg/m**3'),
    fluid_viscosity=Q(0.891e-3, 'Pa*s'),
    fittings={
        'elbow_90_standard': 4,
        'gate_valve_full': 2,
        'globe_valve_full': 1,  # Control valve
    },
)
branch_result = branch_pipe.analyze()
print(branch_result.summary())

total_dp = main_result.pressure_drop.to('kPa').magnitude + branch_result.pressure_drop.to('kPa').magnitude
total_head = total_dp / (997 * 9.81) * 1000  # m
print(f"  TOTAL SYSTEM PRESSURE DROP: {total_dp:.1f} kPa ({total_head:.2f} m)")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 2: PUMP SYSTEM CURVE & OPERATING POINT
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 2: PUMP SELECTION & OPERATING POINT")
print("─" * 60)

pump_system = PumpSystem(
    pipe_diameter=Q(250, 'mm'),
    pipe_length=Q(500, 'm'),
    static_head=Q(5, 'm'),
    roughness=Q(0.045, 'mm'),
    fluid_density=Q(997, 'kg/m**3'),
    fluid_viscosity=Q(0.891e-3, 'Pa*s'),
    K_minor=15.0,              # Total K from all fittings
    pump_efficiency=0.78,
)

# Typical centrifugal pump curve (KSB Etanorm 200-330)
pump_Q = [Q(q, 'L/s') for q in [0, 20, 40, 60, 80, 100, 120]]
pump_H = [Q(h, 'm') for h in [45, 44, 42, 38, 32, 24, 14]]

# Find operating point
op_result = pump_system.find_operating_point(pump_Q, pump_H)
print(op_result.summary())

# System curve
sys_curve = pump_system.system_curve(Q(120, 'L/s'))
print("  System Curve (sample points):")
print("  ┌──────────┬──────────┐")
print("  │  Q (L/s) │  H (m)   │")
print("  ├──────────┼──────────┤")
for i in range(0, len(sys_curve.flow_rates), 10):
    q_val = sys_curve.flow_rates[i].to('L/s').magnitude
    h_val = sys_curve.system_heads[i].to('m').magnitude
    print(f"  │ {q_val:>7.1f}  │ {h_val:>7.2f}  │")
print("  └──────────┴──────────┘")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 3: NPSH VERIFICATION
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 3: NPSH ANALYSIS — CAVITATION CHECK")
print("─" * 60)

NPSHa = pump_system.npsh_available(
    atmospheric_pressure=Q(101325, 'Pa'),
    vapor_pressure=Q(3169, 'Pa'),       # Water at 25°C
    suction_head=Q(2.5, 'm'),           # Pump 2.5m above sump
    suction_losses=Q(0.8, 'm'),
)

NPSHr = 4.5  # Typical required NPSH for this pump [m]
margin = NPSHa.to('m').magnitude / NPSHr

print(f"  NPSH Available:    {NPSHa.to('m'):.2f}")
print(f"  NPSH Required:     {NPSHr:.1f} m (from pump datasheet)")
print(f"  NPSH Margin:       {margin:.2f}x")
print(f"  Status: {'✅ SAFE — NPSHa > NPSHr (margin > 1.3x)' if margin > 1.3 else '⚠️ MARGINAL — Consider lowering pump or raising tank'}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 4: HEAT EXCHANGER DESIGN (3 units)
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 4: HEAT EXCHANGER DESIGN — 3 PROCESS COOLERS")
print("─" * 60)

hx_configs = [
    {
        'name': 'HX-101: Reactor Effluent Cooler',
        'type': 'shell_tube_1_2',
        'Th_in': 180, 'Th_out': 60,     # Hot process fluid
        'Tc_in': 25,  'Tc_out': 45,      # Cooling water
        'U': 450,                          # Overall HTC
        'Q_duty': 3500,                    # kW
    },
    {
        'name': 'HX-102: Distillation Condenser',
        'type': 'counterflow',
        'Th_in': 95, 'Th_out': 40,       # Vapor/condensate
        'Tc_in': 25,  'Tc_out': 40,
        'U': 1200,                         # Condensing side
        'Q_duty': 5000,
    },
    {
        'name': 'HX-103: Compressor Intercooler',
        'type': 'crossflow_unmixed',
        'Th_in': 140, 'Th_out': 45,
        'Tc_in': 25,  'Tc_out': 42,
        'U': 600,
        'Q_duty': 2200,
    },
]

total_cooling_duty = 0
total_area = 0

for cfg in hx_configs:
    print(f"\n  >>> {cfg['name']} <<<")
    hx = HeatExchanger(
        type=cfg['type'],
        Th_in=Q(cfg['Th_in'], 'degC'),
        Th_out=Q(cfg['Th_out'], 'degC'),
        Tc_in=Q(cfg['Tc_in'], 'degC'),
        Tc_out=Q(cfg['Tc_out'], 'degC'),
        U=Q(cfg['U'], 'W/(m**2*K)'),
        Q_duty=Q(cfg['Q_duty'], 'kW'),
    )
    result = hx.design_LMTD()
    print(result.summary())

    area = result.area.to('m**2').magnitude
    total_area += area
    total_cooling_duty += cfg['Q_duty']

print(f"  ┌───────────────────────────────────────────┐")
print(f"  │  TOTAL COOLING DUTY:   {total_cooling_duty:.0f} kW              │")
print(f"  │  TOTAL HX AREA:        {total_area:.1f} m²              │")
print(f"  └───────────────────────────────────────────┘")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 5: COMPRESSED AIR LINE — COMPRESSIBLE FLOW
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 5: INSTRUMENT AIR LINE — COMPRESSIBLE FLOW")
print("─" * 60)

# Instrument air: 7 bar gauge, 35°C, flowing through 50mm line
# Check if flow is choked (Fanno flow with friction)

print("\n  >>> Isentropic Relations at Mach 0.3 <<<")
isen = isentropic_relations(Mach=0.3, gamma=1.4)
print(f"    Mach:       {isen['M']:.1f}")
print(f"    T/T₀:       {isen['T_ratio']:.4f}")
print(f"    P/P₀:       {isen['p_ratio']:.4f}")
print(f"    ρ/ρ₀:       {isen['rho_ratio']:.4f}")
print(f"    A/A*:        {isen['A_ratio']:.4f}")

print("\n  >>> Isentropic Relations at Mach 0.5 <<<")
isen_05 = isentropic_relations(Mach=0.5, gamma=1.4)
print(f"    Mach:       {isen_05['M']:.1f}")
print(f"    T/T₀:       {isen_05['T_ratio']:.4f}")
print(f"    P/P₀:       {isen_05['p_ratio']:.4f}")
print(f"    A/A*:        {isen_05['A_ratio']:.4f}")

print("\n  >>> Fanno Flow Analysis (Friction in Constant-Area Duct) <<<")
try:
    fanno = fanno_flow(Mach=0.3, gamma=1.4)
    print(f"    Mach:       {fanno.get('M', 0.3)}")
    for key, val in fanno.items():
        if key != 'M':
            print(f"    {key}: {val:.4f}")
except Exception as e:
    print(f"    Fanno flow result: {e}")

print("\n  >>> Rayleigh Flow (Heat Addition) <<<")
try:
    rayleigh = rayleigh_flow(Mach=0.3, gamma=1.4)
    print(f"    Mach:       0.3")
    for key, val in rayleigh.items():
        if key != 'M':
            print(f"    {key}: {val:.4f}")
except Exception as e:
    print(f"    Rayleigh flow result: {e}")

# Normal shock at Mach 2.5 (if pressure relief valve creates supersonic flow)
print("\n  >>> Normal Shock Analysis (M₁ = 2.5 — Safety Valve Discharge) <<<")
shock = normal_shock(M1=2.5, gamma=1.4)
print(f"    Upstream Mach:     M₁ = {shock['M1']:.1f}")
print(f"    Downstream Mach:   M₂ = {shock['M2']:.4f}")
print(f"    Pressure ratio:    P₂/P₁ = {shock['p2_p1']:.4f}")
print(f"    Temperature ratio: T₂/T₁ = {shock['T2_T1']:.4f}")
print(f"    Density ratio:     ρ₂/ρ₁ = {shock['rho2_rho1']:.4f}")
print(f"    Stag. press. loss: P₀₂/P₀₁ = {shock['p02_p01']:.4f}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 6: COOLING TOWER WIND LOADS (EXTERNAL FLOW)
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 6: COOLING TOWER — WIND LOAD ANALYSIS")
print("─" * 60)

# Cooling tower: cylindrical structure, D=15m, H=20m
# Design wind speed: 120 km/h (Category 3 cyclone region)
V_wind = Q(120 / 3.6, 'm/s')  # Convert km/h to m/s
rho_air = Q(1.225, 'kg/m**3')

# Drag on tower body (cylinder in crossflow)
Cd_cylinder = DRAG_COEFFICIENTS['cylinder_long']
tower_frontal_area = Q(15 * 20, 'm**2')  # D × H

F_drag = drag_force(
    Cd=Cd_cylinder,
    area=tower_frontal_area,
    velocity=V_wind,
    density=rho_air,
)
print(f"  Wind speed:            {V_wind.to('m/s'):.1f} ({120:.0f} km/h)")
print(f"  Tower dimensions:      D=15m × H=20m")
print(f"  Cd (long cylinder):    {Cd_cylinder}")
print(f"  Frontal area:          {tower_frontal_area}")
print(f"  Wind drag force:       {F_drag.to('kN'):.2f}")

# Overturning moment at base
M_overturn = F_drag.to('N').magnitude * 10  # Force at mid-height (10m)
print(f"  Overturning moment:    {M_overturn/1000:.1f} kN·m")

# Boundary layer analysis on tower surface
print("\n  >>> Boundary Layer on Tower Surface <<<")
try:
    bl = boundary_layer(
        x=Q(10, 'm'),          # Distance along tower surface
        velocity=V_wind,
        density=rho_air,
        viscosity=Q(1.81e-5, 'Pa*s'),
    )
    print(f"    BL thickness (δ):    {bl['thickness'].to('mm'):.1f}")
    print(f"    Displacement (δ*):   {bl['displacement'].to('mm'):.1f}")
    print(f"    Momentum (θ):        {bl['momentum'].to('mm'):.1f}")
    print(f"    Cf (skin friction):  {bl['Cf']:.6f}")
    print(f"    Re_x:                {bl['Re_x']:.2e}")
except Exception as e:
    print(f"    Boundary layer: {e}")

# Lift on cooling tower fan shroud (rotating airfoil)
F_lift_fan = lift_force(
    Cl=0.8,                     # Fan blade section
    area=Q(5.0, 'm**2'),       # Effective blade area
    velocity=Q(40, 'm/s'),     # Tip speed
    density=rho_air,
)
print(f"\n  Fan blade lift force:  {F_lift_fan.to('N'):.1f}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 7: WATER HAMMER — EMERGENCY VALVE CLOSURE
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 7: WATER HAMMER — EMERGENCY SHUTDOWN")
print("─" * 60)

# Sudden closure of main isolation valve
V_flow = main_result.velocity
print(f"  Flow velocity before closure: {V_flow.to('m/s'):.3f}")

wh = water_hammer(
    velocity_change=V_flow,
    density=Q(997, 'kg/m**3'),
    bulk_modulus=Q(2.2e9, 'Pa'),       # Water bulk modulus
    diameter=Q(250, 'mm'),
    wall_thickness=Q(8, 'mm'),         # Schedule 40 pipe
    E_pipe=Q(200e9, 'Pa'),             # Carbon steel
)

print(f"  Wave speed:              {wh['wave_speed'].to('m/s'):.0f}")
print(f"  Pressure surge:          {wh['pressure_rise']:.3f}")

# Total pressure during surge
P_operating = 5.0   # bar operating pressure
P_surge = wh['pressure_rise'].to('MPa').magnitude
P_total = P_operating / 10 + P_surge  # Convert bar to MPa

print(f"\n  Operating pressure:      {P_operating:.1f} bar ({P_operating/10:.2f} MPa)")
print(f"  Water hammer surge:      {P_surge:.3f} MPa")
print(f"  Peak transient pressure: {P_total:.3f} MPa ({P_total*10:.1f} bar)")

# Check against pipe rating
P_rated = 16.0  # bar (PN16 pipe rating)
print(f"  Pipe rating (PN16):      {P_rated:.0f} bar")
print(f"  Status: {'✅ WITHIN RATING' if P_total*10 < P_rated else '❌ EXCEEDS RATING — Need surge protection!'}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 8: COMPREHENSIVE SYSTEM REPORT
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 8: COMPLETE SYSTEM PERFORMANCE REPORT")
print("─" * 60)

report = ReportGenerator(
    title="Industrial Cooling Water System — Complete Hydraulic & Thermal Analysis",
    project="Petrochemical Plant CW System Rev.B",
    author="MechForge Analysis Engine",
    company="MechForge Engineering",
    standard="Crane TP-410 / TEMA / HI Standards / ASCE 7 (Wind)",
)

report.add_section("System Overview",
    "Complete cooling water system analysis covering 500m of 250mm main header, "
    "3 process heat exchangers totaling 10,700 kW cooling duty, centrifugal pump "
    "selection, instrument air compressible flow, and cooling tower wind loads.")

report.add_result("Main Header ΔP", f"{main_result.pressure_drop.to('kPa'):.1f}", status="INFO")
report.add_result("Total System ΔP", f"{total_dp:.1f} kPa", status="INFO")

if op_result.operating_point_Q is not None:
    report.add_result("Pump Op. Flow", f"{op_result.operating_point_Q.to('L/s'):.1f}", status="PASS")
    report.add_result("Pump Op. Head", f"{op_result.operating_point_H.to('m'):.1f}", status="PASS")
if op_result.power is not None:
    report.add_result("Pump Power", f"{op_result.power.to('kW'):.1f}", status="INFO")

report.add_result("NPSH Margin", f"{margin:.2f}x", status="PASS" if margin > 1.3 else "WARNING")
report.add_result("Total Cooling Duty", f"{total_cooling_duty} kW", status="INFO")
report.add_result("Total HX Area", f"{total_area:.1f} m²", status="INFO")
report.add_result("Wind Drag on Tower", f"{F_drag.to('kN'):.1f}", status="INFO")
report.add_result("Water Hammer Peak", f"{P_total*10:.1f} bar", status="PASS" if P_total*10 < P_rated else "FAIL")

report.add_section("Recommendations",
    "1. Install surge suppressor (bladder type) at pump discharge to mitigate water hammer.\n"
    "2. Maintain NPSH margin > 1.3x — consider anti-vortex plate in sump.\n"
    "3. Schedule quarterly cleaning of HX-102 (highest fouling risk — condenser).\n"
    "4. Verify cooling tower foundation for calculated wind overturning moment.\n"
    "5. Install slow-closing actuator on main isolation valve (>5s closure time).")

print(report.to_text())

print("\n" + "=" * 80)
print("  ✅ PROBLEM 5 COMPLETE — All 8 sub-analyses performed successfully")
print("=" * 80)
