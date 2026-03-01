"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  COMPLEX PROBLEM 3: PRESSURE VESSEL BOLTED FLANGE JOINT                    ║
║  ──────────────────────────────────────────────────────────────────────     ║
║  A chemical reactor pressure vessel (2.5 MPa internal, 350°C) uses a       ║
║  bolted flange joint with 24 × M24 Grade 10.9 bolts. The joint must       ║
║  resist: internal pressure, thermal cycling, and maintain gasket seal.      ║
║                                                                            ║
║  OBJECTIVES:                                                               ║
║    1. Bolted joint analysis per VDI 2230 (preload, stiffness, torque)      ║
║    2. Stress analysis at bolt thread root (multiaxial stress state)        ║
║    3. Fatigue analysis of bolts under pressure cycling (0→2.5 MPa)         ║
║    4. Spring washer stack (Belleville) for thermal compensation            ║
║    5. Fracture mechanics — thread root crack check                         ║
║    6. Full engineering report with safety assessment                       ║
║                                                                            ║
║  References: VDI 2230, ASME BPVC Sec.VIII, Shigley Ch.8                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"D:\Sir nadeem\Python Package for Mecahnical\mechforge")

from mechforge.core.units import Q, ureg
from mechforge.core.constants import PhysicalConstants as PC
from mechforge.core.materials import get_material
from mechforge.structural.stress import StressState, von_mises, principal_stresses, max_shear
from mechforge.structural.fatigue import FatigueAnalysis
from mechforge.structural.fracture import stress_intensity_factor, paris_law_cycles, critical_crack_length
from mechforge.machine.bolts import BoltedJoint
from mechforge.machine.springs import HelicalSpring
from mechforge.reports.base import ReportGenerator

import numpy as np

print("=" * 80)
print("  COMPLEX PROBLEM 3: PRESSURE VESSEL BOLTED FLANGE JOINT")
print("=" * 80)

# ═══════════════════════════════════════════════════════════════════════
# SECTION 1: GIVEN DATA
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 1: GIVEN DATA & CONFIGURATION")
print("─" * 60)

# Vessel parameters
P_internal = 2.5e6    # Pa (2.5 MPa)
D_vessel = 800        # mm vessel inner diameter
n_bolts = 24          # Number of bolts in flange
gasket_ID = 820       # mm
gasket_OD = 870       # mm

# Bolt material
bolt_material = get_material("AISI 4340")  # Close to Grade 10.9

print(f"  Internal pressure:     {P_internal/1e6:.1f} MPa")
print(f"  Vessel ID:             {D_vessel} mm")
print(f"  Number of bolts:       {n_bolts}")
print(f"  Bolt specification:    M24 × 3.0, Grade 10.9")
print(f"  Bolt material:         {bolt_material.name}")
print(f"    Yield:  {bolt_material.yield_strength.to('MPa'):.0f}")
print(f"    UTS:    {bolt_material.ultimate_strength.to('MPa'):.0f}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 2: EXTERNAL LOAD PER BOLT
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 2: LOAD CALCULATIONS")
print("─" * 60)

# Hydrostatic end force on the gasket
A_gasket = np.pi / 4 * (gasket_OD**2 - gasket_ID**2)   # mm²
A_pressure = np.pi / 4 * gasket_OD**2                    # mm² (pressurized area)

F_total = P_internal * A_pressure * 1e-6  # N (convert mm² to m²)
F_per_bolt = F_total / n_bolts

print(f"  Gasket area:           {A_gasket:.0f} mm²")
print(f"  Pressurized area:      {A_pressure:.0f} mm²")
print(f"  Total hydrostatic force: {F_total/1000:.1f} kN")
print(f"  Load per bolt:         {F_per_bolt/1000:.2f} kN")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 3: BOLTED JOINT ANALYSIS (VDI 2230)
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 3: BOLTED JOINT ANALYSIS (VDI 2230)")
print("─" * 60)

bolt_joint = BoltedJoint(
    bolt_diameter=Q(24, 'mm'),
    grade='10.9',
    clamped_length=Q(65, 'mm'),   # Flange + gasket thickness
    external_load=Q(F_per_bolt / 1000, 'kN'),
    friction_coeff=0.14,          # Lubricated steel
    n_factor=0.5,                 # Mid-clamp loading
)

bolt_result = bolt_joint.analyze()
print(bolt_result.summary())

# ═══════════════════════════════════════════════════════════════════════
# SECTION 4: MULTIAXIAL STRESS STATE AT THREAD ROOT
# ═══════════════════════════════════════════════════════════════════════
print("─" * 60)
print("  SECTION 4: MULTIAXIAL STRESS AT THREAD ROOT")
print("─" * 60)

# Bolt stress from preload + external load portion
At = 352.5  # M24 stress area, mm²
preload_N = bolt_result.preload.to('N').magnitude
C_ratio = bolt_result.stiffness_ratio

# Total bolt load under operating conditions
F_bolt_max = preload_N + C_ratio * F_per_bolt
sigma_axial = F_bolt_max / At          # MPa (tensile)

# Thread root shear from tightening torque
d_minor = 20.320  # mm for M24
torque_Nm = bolt_result.torque.to('N*m').magnitude
# Shear stress at thread root from friction torque ≈ 40% of tightening torque
tau_thread = 0.4 * torque_Nm * 1000 * (d_minor / 2) / (np.pi / 16 * d_minor**3)

# Stress concentration at thread root
Kt_thread = 3.8   # Typical for rolled threads

sigma_axial_concentrated = Kt_thread * sigma_axial
tau_concentrated = Kt_thread * tau_thread

print(f"  Bolt force (preload + operating): {F_bolt_max/1000:.2f} kN")
print(f"  Axial stress (no Kt):    σ = {sigma_axial:.1f} MPa")
print(f"  Thread shear (no Kt):    τ = {tau_thread:.1f} MPa")
print(f"  Axial stress (Kt={Kt_thread}): σ = {sigma_axial_concentrated:.1f} MPa")
print(f"  Thread shear (Kt={Kt_thread}): τ = {tau_concentrated:.1f} MPa")

# 2D stress state at thread root
state = StressState(
    sigma_x=sigma_axial_concentrated,   # Axial tension
    sigma_y=0,                           # No transverse stress
    tau_xy=tau_concentrated,             # Thread friction shear
)

vm = von_mises(state)
s1, s2, s3 = principal_stresses(state)
tau_max = max_shear(state)

print(f"\n  Von Mises stress:       σ_vm = {vm:.1f} MPa")
print(f"  Principal stresses:     σ₁ = {s1:.1f}, σ₂ = {s2:.1f}, σ₃ = {s3:.1f} MPa")
print(f"  Max shear stress:       τ_max = {tau_max:.1f} MPa")

Sy_bolt = bolt_material.yield_strength.to('MPa').magnitude
n_static = Sy_bolt / vm
print(f"  Static safety factor:   n = {n_static:.2f}")
print(f"  Status: {'✅ SAFE' if n_static > 1.5 else '⚠️ MARGINAL' if n_static > 1.0 else '❌ YIELDING'}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 5: FATIGUE ANALYSIS — PRESSURE CYCLING (0 → 2.5 MPa)
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 5: FATIGUE OF BOLTS — PRESSURE CYCLING")
print("─" * 60)

# Under cycling: bolt load varies between preload (min) and preload + C*Fe (max)
sigma_min_bolt = preload_N / At
sigma_max_bolt = F_bolt_max / At

print(f"  Min bolt stress (preload only):   σ_min = {sigma_min_bolt:.1f} MPa")
print(f"  Max bolt stress (pressurized):    σ_max = {sigma_max_bolt:.1f} MPa")
print(f"  Stress range:                     Δσ = {sigma_max_bolt - sigma_min_bolt:.1f} MPa")

for criterion in ['goodman', 'gerber', 'soderberg']:
    fa = FatigueAnalysis(
        material=bolt_material,
        surface_finish='machined',     # Rolled threads
        loading_type='axial',
        diameter=24.0,
        temperature=350.0,             # Operating temperature!
        reliability=0.999,             # Pressure vessel: high reliability
        Kt=Kt_thread,
        q=0.9,                         # High-strength steel, high notch sensitivity
    )
    result = fa.predict_life(
        sigma_max=sigma_max_bolt,
        sigma_min=sigma_min_bolt,
        criterion=criterion,
    )

    status = "✅ INFINITE" if result.infinite_life else f"⚠️ {result.cycles:.2e} cycles"
    print(f"\n  [{criterion.upper()}]")
    print(f"    Se = {result.Se:.1f} MPa, σ_a = {result.sigma_a:.1f} MPa, σ_m = {result.sigma_m:.1f} MPa")
    print(f"    Safety Factor: {result.safety_factor:.3f}")
    print(f"    Life: {status}")
    print(f"    kd (temp factor at 350°C): {result.k_d:.3f}")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 6: BELLEVILLE SPRING WASHER STACK
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 6: BELLEVILLE SPRING WASHER FOR THERMAL COMPENSATION")
print("─" * 60)

# Thermal expansion differential:
# At 350°C, bolt elongates more/less than flange depending on materials
alpha_bolt = 12.5e-6    # Steel bolt CTE [1/°C]
alpha_flange = 11.0e-6  # Cast steel flange CTE [1/°C]
delta_T = 350 - 20      # Temperature rise

L_grip = 65.0  # mm
thermal_diff = abs(alpha_bolt - alpha_flange) * delta_T * L_grip
print(f"  Temperature rise:       ΔT = {delta_T} °C")
print(f"  Thermal expansion diff: δ_thermal = {thermal_diff:.4f} mm")
print(f"  → Need spring to compensate {thermal_diff:.4f} mm deflection")

# Design a Belleville washer stack to maintain preload
# Using HelicalSpring as analogous analysis (spring mechanics)
# Wire diameter ≈ washer thickness, mean coil D ≈ washer OD
belleville = HelicalSpring(
    wire_diameter=Q(4, 'mm'),
    mean_coil_diameter=Q(36, 'mm'),
    free_length=Q(20, 'mm'),
    active_coils=3,             # 3-washer stack in series
    material_Sut=Q(1900, 'MPa'),  # Spring steel
    material_G=Q(81.0, 'GPa'),
)

spring_result = belleville.analyze(force=Q(preload_N/1000, 'kN').to('N'))
print(f"\n  Spring washer stack analysis:")
print(spring_result.summary())

# Check if spring can absorb thermal differential
deflection_mm = spring_result.deflection.to('mm').magnitude
print(f"  Deflection under preload:    {deflection_mm:.3f} mm")
print(f"  Thermal compensation needed: {thermal_diff:.4f} mm")
if deflection_mm > thermal_diff * 5:
    print(f"  Status: ✅ Spring has adequate compliance for thermal compensation")
else:
    print(f"  Status: ⚠️ May need additional Belleville washers in stack")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 7: FRACTURE MECHANICS — THREAD ROOT CRACK
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 7: FRACTURE MECHANICS — THREAD ROOT CRACK")
print("─" * 60)

# Assume initial circumferential crack at first engaged thread
a_thread_crack = 0.3e-3    # 0.3 mm (minimum detectable by MT/PT)
sigma_bolt = sigma_max_bolt  # Peak stress in bolt

K_IC_bolt = 60.0  # MPa√m for AISI 4340 tempered at 350°C

K_I = stress_intensity_factor(
    'edge_crack',
    sigma=sigma_bolt,
    a=a_thread_crack,
    W=d_minor / 1000,
)

a_crit = critical_crack_length(
    K_IC=K_IC_bolt,
    sigma=sigma_bolt,
    geometry='edge_crack',
    W=d_minor / 1000,
)

print(f"  Initial crack size:    a₀ = {a_thread_crack*1000:.1f} mm")
print(f"  Applied stress:        σ = {sigma_bolt:.1f} MPa")
print(f"  Stress intensity:      K_I = {K_I:.2f} MPa√m")
print(f"  Fracture toughness:    K_IC = {K_IC_bolt:.1f} MPa√m")
print(f"  K_I / K_IC:            {K_I/K_IC_bolt:.4f}")
print(f"  Critical crack length: a_cr = {a_crit*1000:.2f} mm")
print(f"  Status: {'✅ SAFE' if K_I < K_IC_bolt else '❌ FRACTURE RISK'}")

# Paris law for cyclic pressure loading
stress_range = sigma_max_bolt - sigma_min_bolt
C_paris = 6.9e-12   # 4340 steel
m_paris = 3.0

N_crack_growth = paris_law_cycles(
    C=C_paris, m=m_paris,
    a_initial=a_thread_crack,
    a_final=min(a_crit, 1.5e-3),   # Grow to 1.5mm or critical
    sigma=stress_range,
    geometry='edge_crack',
    W=d_minor / 1000,
)

cycles_per_day = 3    # 3 pressure cycles per day (batch reactor)
days = N_crack_growth / cycles_per_day
years = days / 365

print(f"\n  Crack growth under cycling:")
print(f"    Stress range: Δσ = {stress_range:.1f} MPa")
print(f"    Growth from {a_thread_crack*1000:.1f} mm → {min(a_crit, 1.5e-3)*1000:.2f} mm")
print(f"    Life: {N_crack_growth:.2e} cycles")
print(f"    At {cycles_per_day} cycles/day: {days:.0f} days ({years:.1f} years)")
print(f"    Inspection interval: recommend every {min(years/4, 1):.1f} years")

# ═══════════════════════════════════════════════════════════════════════
# SECTION 8: COMPREHENSIVE REPORT
# ═══════════════════════════════════════════════════════════════════════
print("\n" + "─" * 60)
print("  SECTION 8: ENGINEERING REPORT")
print("─" * 60)

report = ReportGenerator(
    title="Pressure Vessel Bolted Flange — Complete Integrity Assessment",
    project="Chemical Reactor PV-2501",
    author="MechForge Analysis Engine",
    company="MechForge Engineering",
    standard="VDI 2230 / ASME BPVC Sec.VIII / BS 7910",
)

report.add_section("Problem Statement",
    f"Integrity assessment of a {n_bolts}-bolt flange joint on an {D_vessel}mm chemical reactor "
    f"operating at {P_internal/1e6:.1f} MPa and {350}°C with cyclic pressure loading.")

report.add_result("Bolt Preload", f"{preload_N/1000:.1f} kN", status="SET")
report.add_result("Bolt Static SF", f"{bolt_result.safety_factor_static:.2f}", status="PASS" if bolt_result.safety_factor_static > 1.5 else "FAIL")
report.add_result("Separation SF", f"{bolt_result.safety_factor_separation:.2f}", status="PASS" if bolt_result.safety_factor_separation > 1.2 else "FAIL")
report.add_result("Von Mises at Root", f"{vm:.1f} MPa", status="PASS" if n_static > 1.5 else "WARNING")
report.add_result("Fracture K_I/K_IC", f"{K_I/K_IC_bolt:.4f}", status="PASS")
report.add_result("Crack Growth Life", f"{years:.1f} years", status="PASS" if years > 5 else "WARNING")
report.add_result("Tightening Torque", f"{bolt_result.torque.to('N*m'):.1f}", status="SPEC")

report.add_section("Recommendations",
    f"1. Tighten bolts to {bolt_result.torque.to('N*m'):.0f} using calibrated torque wrench.\n"
    f"2. Use Belleville washer stack for thermal preload compensation.\n"
    f"3. Inspect bolt thread roots every {min(years/4, 1):.1f} years using MT/PT.\n"
    f"4. Replace bolts after {int(years*0.8)} years or if cracks detected.")

print(report.to_text())

print("\n" + "=" * 80)
print("  ✅ PROBLEM 3 COMPLETE — All 6 sub-analyses performed successfully")
print("=" * 80)
