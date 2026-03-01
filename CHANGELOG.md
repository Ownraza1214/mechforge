# Changelog

All notable changes to MechForge will be documented in this file.

## [0.1.0] — 2025-06-22

### 🎉 Initial Release

**Core:**
- Material database with 500+ pre-loaded materials across 22 categories
- Full Pint unit integration (Q, Q_, ureg)
- Physical constants library (25+ constants)
- Input validation and custom exception hierarchy

**Structural Analysis:**
- 2D/3D stress analysis (StressState, MohrsCircle, von Mises, max shear)
- Peterson's stress concentration factors (4 geometries)
- Fatigue analysis with Marin correction factors (Goodman, Gerber, Soderberg)
- Miner's rule for cumulative damage
- LEFM fracture mechanics (K_I, Paris law, critical crack length)

**Machine Design:**
- Shaft analysis (combined loading, deflection, twist, critical speed)
- Spur gear rating per AGMA 2101 (bending + contact stress)
- Rolling bearing selection with L10 life (4 types, built-in catalog)
- Bolted joint analysis per VDI 2230 (17 metric sizes, 7 grades)
- Helical spring design (Wahl factor, natural frequency, buckling)

**Fluid Mechanics:**
- Pipe flow (Darcy-Weisbach, Colebrook friction, 17 fitting types)
- Pump system analysis (operating point, NPSH, system curves)
- Compressible flow (isentropic, normal shock, Fanno, Rayleigh)
- External flow (drag, lift, boundary layer)
- Water hammer analysis

**Thermal Engineering:**
- Power cycles (Rankine, Brayton, Otto, Diesel)
- Heat transfer (conduction, convection, radiation, fins)
- Heat exchanger design (LMTD and ε-NTU, 5 HX types)

**Reports:**
- Automated text report generation
- Structured sections, results tables, pass/fail indicators

**Quality:**
- 91 unit tests — all passing
- 5 complex solved engineering problems
- Published to PyPI as `mechforge`
