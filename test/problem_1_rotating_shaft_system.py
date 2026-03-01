"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  COMPLEX PROBLEM 1: Industrial Centrifugal Pump Drive Shaft Design         ║
║  ──────────────────────────────────────────────────────────────────────     ║
║  A centrifugal pump in a petrochemical plant is driven by a 75 kW motor    ║
║  at 1450 RPM through a solid AISI 4340 steel shaft. The shaft carries:     ║
║    • Combined bending from impeller weight (1200 N) and belt pull (3500 N) ║
║    • Steady torsion from the 75 kW power transmission                      ║
║    • Fatigue loading (fully reversed bending + steady torsion)             ║
║    • Stress concentrations at keyway (Kt=2.14) and shoulder fillet         ║
║                                                                            ║
║  OBJECTIVES:                                                               ║
║    1. Size the shaft using ASME DE-Goodman criterion                       ║
║    2. Perform detailed stress analysis (von Mises, principal, Mohr's)      ║
║    3. Full fatigue life prediction (Goodman, Gerber, Soderberg)            ║
║    4. Fracture mechanics check (edge crack at keyway root)                 ║
║    5. Select suitable bearings for 40,000 hours L10 life                   ║
║    6. Check critical speed against operating speed                         ║
║    7. Generate a comprehensive engineering report                          ║
║                                                                            ║
║  References: Shigley's MED Ch.7, ASME B106.1M, ISO 281                    ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"D:\Sir nadeem\Python Package for Mecahnical\mechforge")

# ─── MechForge Imports ──────────────────────────────────────────────
from mechforge.core.units import Q, ureg
from mechforge.core.materials import get_material, Material
from mechforge.core.constants import PhysicalConstants as PC
from mechforge.structural.stress import StressState, von_mises, principal_stresses, max_shear, stress_concentration_factor
from mechforge.structural.fatigue import FatigueAnalysis
from mechforge.structural.fracture import stress_intensity_factor, paris_law_cycles, critical_crack_length
from mechforge.machine.shaft import Shaft
from mechforge.machine.bearings import BearingSelection
from mechforge.reports.base import ReportGenerator

import numpy as np

print("=" * 80)
print("  COMPLEX PROBLEM 1: CENTRIFUGAL PUMP DRIVE SHAFT — COMPLETE DESIGN")
print("=" * 80)

# ═══════════════════════════════════════════════════════════════════════
# SECTION 1: GIVEN DATA & MATERIAL SELECTION
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 1: GIVEN DATA & MATERIAL SELECTION")
print("─" * 60)

material = get_material("AISI 4340")
print(f"  Material:           {material.name}")
print(f"  Yield Strength:     {material.yield_strength.to('MPa'):.0f}")
print(f"  Ultimate Strength:  {material.ultimate_strength.to('MPa'):.0f}")
print(f"  Elastic Modulus:    {material.elastic_modulus.to('GPa'):.0f}")

# Operating conditions
power = Q(75, 'kW')             # Motor power
speed = Q(1450, 'rpm')          # Operating speed
impeller_weight = Q(1200, 'N')  # Radial force from impeller
belt_pull = Q(3500, 'N')        # Belt tension force
shaft_length = Q(600, 'mm')     # Total shaft span
shaft_diameter = Q(55, 'mm')    # Trial diameter

# Stress concentration factors
Kt_keyway_bending = 2.14        # Keyway in bending
Kt_keyway_torsion = 3.0         # Keyway in torsion
Kt_fillet = 1.7                 # Shoulder fillet

print(f"\n  Power:              {power}")
print(f"  Speed:              {speed}")
print(f"  Impeller Weight:    {impeller_weight}")
print(f"  Belt Pull:          {belt_pull}")
print(f"  Shaft Span:         {shaft_length}")
print(f"  Trial Diameter:     {shaft_diameter}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 2: COMBINED LOAD CALCULATION
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 2: COMBINED LOAD CALCULATION")
print("─" * 60)

# Calculate torque from power and speed
omega = speed.to('rad/s')
torque = power / omega
print(f"  Angular velocity:    {omega:.2f}")
print(f"  Transmitted Torque:  {torque.to('N*m'):.2f}")

# Resultant bending force (impeller + belt pull at 90°)
F_resultant = np.sqrt(impeller_weight.magnitude**2 + belt_pull.magnitude**2)
print(f"  Resultant radial F:  {F_resultant:.1f} N")

# Maximum bending moment (simply supported, load at center)
M_max = Q(F_resultant * shaft_length.to('m').magnitude / 4, 'N*m')
print(f"  Max Bending Moment:  {M_max:.2f}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 3: SHAFT ANALYSIS (MechForge Shaft Module)
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 3: SHAFT ANALYSIS — ASME DE-Goodman")
print("─" * 60)

shaft = Shaft(
    length=shaft_length,
    diameter=shaft_diameter,
    torque=torque,
    material=material,
    bending_moment=M_max,
    Kt_bending=Kt_keyway_bending,
    Kt_torsion=Kt_keyway_torsion,
)

shaft_result = shaft.analyze()
print(shaft_result.summary())

# ═══════════════════════════════════════════════════════════════════════
# SECTION 4: DETAILED STRESS ANALYSIS (2D State at Critical Point)
# ═══════════════════════════════════════════════════════════════════════
print("─" * 60)
print("  SECTION 4: DETAILED STRESS STATE AT KEYWAY ROOT")
print("─" * 60)

# Get numerical stress values at critical point
d = shaft_diameter.to('m').magnitude
sigma_bending = Kt_keyway_bending * 32 * M_max.magnitude / (np.pi * d**3)  # MPa adjusted
sigma_bending_mpa = sigma_bending / 1e6  # Convert from Pa-like to MPa via manual calc

# Recalculate properly in MPa
d_mm = shaft_diameter.to('mm').magnitude
M_Nmm = M_max.to('N*mm').magnitude
T_Nmm = torque.to('N*mm').magnitude

sigma_b = Kt_keyway_bending * 32 * M_Nmm / (np.pi * d_mm**3)    # MPa
tau_t = Kt_keyway_torsion * 16 * T_Nmm / (np.pi * d_mm**3)      # MPa

print(f"  Bending stress (with Kt):  σ_b = {sigma_b:.2f} MPa")
print(f"  Torsion stress (with Kt):  τ_t = {tau_t:.2f} MPa")

# Create stress state and analyze
state = StressState(sigma_x=sigma_b, sigma_y=0, tau_xy=tau_t)

vm = von_mises(state)
s1, s2, s3 = principal_stresses(state)
tau_max = max_shear(state)

print(f"\n  Von Mises stress:          σ_vm = {vm:.2f} MPa")
print(f"  Principal stress σ₁:       {s1:.2f} MPa")
print(f"  Principal stress σ₂:       {s2:.2f} MPa")
print(f"  Principal stress σ₃:       {s3:.2f} MPa")
print(f"  Maximum shear stress:      τ_max = {tau_max:.2f} MPa")

# Safety factors
Sy = material.yield_strength.to('MPa').magnitude
Sut = material.ultimate_strength.to('MPa').magnitude

n_vonmises = Sy / vm
n_tresca = 0.5 * Sy / tau_max

print(f"\n  Safety Factor (Von Mises):  n = {n_vonmises:.2f}")
print(f"  Safety Factor (Tresca):     n = {n_tresca:.2f}")

# Stress concentration at shoulder fillet using MechForge
Kt_calc = stress_concentration_factor('shoulder_fillet', D=65.0, d=55.0, r=3.0)
print(f"\n  Kt (shoulder fillet, D=65, d=55, r=3): {Kt_calc:.3f}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 5: FATIGUE LIFE PREDICTION (3 Criteria)
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 5: FATIGUE LIFE PREDICTION")
print("─" * 60)

# Fully reversed bending + steady torsion
# σ_max = +σ_b (tension on top), σ_min = -σ_b (compression on top)
sigma_max = sigma_b
sigma_min = -sigma_b

for criterion in ['goodman', 'gerber', 'soderberg']:
    fa = FatigueAnalysis(
        material=material,
        surface_finish='machined',
        loading_type='bending',
        diameter=d_mm,
        temperature=80.0,         # Pump operating temp 80°C
        reliability=0.99,
        Kt=Kt_keyway_bending,
        q=0.85,                   # Notch sensitivity for steel
    )
    result = fa.predict_life(sigma_max=sigma_max, sigma_min=sigma_min, criterion=criterion)

    status = "✅ INFINITE LIFE" if result.infinite_life else f"⚠️ FINITE LIFE: {result.cycles:.2e} cycles"
    print(f"\n  [{criterion.upper()}]")
    print(f"    Corrected Endurance Limit Se:  {result.Se:.1f} MPa")
    print(f"    Alternating stress σ_a:        {result.sigma_a:.1f} MPa")
    print(f"    Mean stress σ_m:               {result.sigma_m:.1f} MPa")
    print(f"    Safety Factor:                 {result.safety_factor:.3f}")
    print(f"    Fatigue Life:                  {status}")
    print(f"    Correction factors — ka={result.k_a:.3f}, kb={result.k_b:.3f}, "
          f"kc={result.k_c:.3f}, kd={result.k_d:.3f}, ke={result.k_e:.3f}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 6: FRACTURE MECHANICS — EDGE CRACK AT KEYWAY
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 6: FRACTURE MECHANICS — EDGE CRACK AT KEYWAY ROOT")
print("─" * 60)

# Assume initial crack detected at keyway root during inspection
a_initial = 0.5e-3   # 0.5 mm initial crack
a_inspect = 2.0e-3   # 2.0 mm inspection limit

# K_IC for AISI 4340 tempered steel ≈ 50 MPa√m
K_IC = 50.0

# Stress intensity at current crack size
K_I = stress_intensity_factor('edge_crack', sigma=sigma_b, a=a_initial, W=d_mm/1000)
print(f"  Initial crack size:        a₀ = {a_initial*1000:.1f} mm")
print(f"  Stress intensity K_I:      {K_I:.2f} MPa√m")
print(f"  Fracture toughness K_IC:   {K_IC:.1f} MPa√m")
print(f"  K_I / K_IC ratio:          {K_I/K_IC:.3f}")

if K_I < K_IC:
    print(f"  Status: ✅ SAFE — K_I < K_IC, no immediate fracture risk")
else:
    print(f"  Status: ❌ CRITICAL — K_I ≥ K_IC, fracture imminent!")

# Critical crack length
a_crit = critical_crack_length(K_IC=K_IC, sigma=sigma_b, geometry='edge_crack')
print(f"\n  Critical crack length:     a_cr = {a_crit*1000:.2f} mm")

# Paris law crack growth life (AISI 4340: C=3.6e-11, m=3.0)
C_paris = 3.6e-11   # m/cycle / (MPa√m)^m
m_paris = 3.0

N_growth = paris_law_cycles(
    C=C_paris, m=m_paris,
    a_initial=a_initial,
    a_final=min(a_inspect, a_crit),
    sigma=sigma_b,
    geometry='edge_crack',
    W=d_mm / 1000,
)
print(f"  Paris Law crack growth life:")
print(f"    From {a_initial*1000:.1f} mm to {min(a_inspect, a_crit)*1000:.2f} mm")
print(f"    Remaining life:          N = {N_growth:.2e} cycles")

# Convert cycles to hours at 1450 rpm
hours = N_growth / (speed.to('rpm').magnitude * 60)
print(f"    Remaining life:          {hours:.0f} hours ({hours/8760:.1f} years)")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 7: BEARING SELECTION — Both Supports
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 7: BEARING SELECTION (ISO 281)")
print("─" * 60)

# Reaction forces (simply supported beam, load at center)
R_A = Q(F_resultant / 2, 'N')
R_B = Q(F_resultant / 2, 'N')

# Bearing A — Drive end (takes some axial thrust from impeller)
axial_thrust = Q(800, 'N')  # Typical pump axial thrust

print("\n  >>> BEARING A (Drive End) <<<")
bearing_A = BearingSelection(
    type='angular_contact',
    bore=Q(55, 'mm'),
    radial_load=R_A.to('kN'),
    axial_load=axial_thrust.to('kN'),
    speed=speed,
    desired_life_hours=40000,
    reliability=0.99,
)
result_A = bearing_A.analyze()
print(result_A.summary())

print("  >>> BEARING B (Non-Drive End) <<<")
bearing_B = BearingSelection(
    type='deep_groove',
    bore=Q(55, 'mm'),
    radial_load=R_B.to('kN'),
    speed=speed,
    desired_life_hours=40000,
    reliability=0.99,
)
result_B = bearing_B.analyze()
print(result_B.summary())

# ═══════════════════════════════════════════════════════════════════════
# SECTION 8: CRITICAL SPEED CHECK
# ═══════════════════════════════════════════════════════════════════════
print("─" * 60)
print("  SECTION 8: CRITICAL SPEED CHECK")
print("─" * 60)

crit_speed = shaft_result.critical_speed
speed_ratio = speed.to('rpm').magnitude / crit_speed.to('rpm').magnitude

print(f"  Operating speed:    {speed}")
print(f"  1st critical speed: {crit_speed.to('rpm'):.0f}")
print(f"  Speed ratio:        {speed_ratio:.3f}")

if speed_ratio < 0.7:
    print(f"  Status: ✅ SAFE — Operating well below critical speed")
elif speed_ratio < 0.85:
    print(f"  Status: ⚠️ CAUTION — Approaching critical speed zone")
else:
    print(f"  Status: ❌ DANGER — Too close to / above critical speed!")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 9: COMPREHENSIVE ENGINEERING REPORT
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 9: ENGINEERING REPORT")
print("─" * 60)

report = ReportGenerator(
    title="Centrifugal Pump Drive Shaft — Complete Design Analysis",
    project="Petrochemical Plant Pump Upgrade",
    author="MechForge Analysis Engine",
    company="MechForge Engineering",
    standard="ASME B106.1M / ISO 281 / Shigley's MED 11th Ed.",
)

report.add_section("Problem Statement",
    "Design and verify a 75 kW centrifugal pump drive shaft operating at "
    "1450 RPM under combined bending and torsion with fatigue loading.")

report.add_result("Shaft Diameter", f"{d_mm} mm", status="SELECTED")
report.add_result("Von Mises Stress", f"{vm:.1f} MPa", status="PASS" if n_vonmises > 1.5 else "FAIL")
report.add_result("Shaft Safety Factor", f"{shaft_result.safety_factor:.2f}", status="PASS" if shaft_result.safety_factor > 1.5 else "FAIL")
report.add_result("Critical Speed Ratio", f"{speed_ratio:.3f}", status="PASS" if speed_ratio < 0.7 else "FAIL")
report.add_result("K_I / K_IC Ratio", f"{K_I/K_IC:.3f}", status="PASS" if K_I < K_IC else "FAIL")
report.add_result("Crack Growth Life", f"{hours:.0f} hours", status="PASS" if hours > 40000 else "WARNING")

report.add_section("Conclusions",
    f"The {d_mm} mm AISI 4340 shaft is {'ADEQUATE' if shaft_result.safety_factor > 1.5 else 'INADEQUATE'} "
    f"for the specified loading with a safety factor of {shaft_result.safety_factor:.2f}. "
    f"Fatigue life under Paris Law crack growth is estimated at {hours:.0f} operating hours.")

print(report.to_text())

print("\n" + "=" * 80)
print("  ✅ PROBLEM 1 COMPLETE — All 7 sub-analyses performed successfully")
print("=" * 80)
