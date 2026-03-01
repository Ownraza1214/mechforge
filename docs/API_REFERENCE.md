# MechForge API Reference

> **Complete API documentation for MechForge v0.1.0**

For quick start examples and overview, see the main [README.md](../README.md).

---

## Table of Contents

1. [Core Module](#1-core-module)
2. [Structural Module](#2-structural-module)
3. [Machine Module](#3-machine-module)
4. [Fluids Module](#4-fluids-module)
5. [Thermal Module](#5-thermal-module)
6. [Reports Module](#6-reports-module)

---

## 1. Core Module

### 1.1 Units (`mechforge.core.units`)

```python
from mechforge import Q, Q_, ureg
```

| Symbol | Description |
|--------|-------------|
| `ureg` | Shared Pint UnitRegistry instance |
| `Q` / `Q_` | Shorthand for `ureg.Quantity` |

**Usage:**
```python
force = Q(50, 'kN')
area = Q(200, 'mm**2')
stress = (force / area).to('MPa')  # → 250 MPa
```

### 1.2 Materials (`mechforge.core.materials`)

```python
from mechforge import get_material, list_materials, MaterialDatabase
```

**`get_material(name: str) -> Material`** — Retrieve a material by name (case-insensitive fuzzy match).

**`list_materials(category: str = None) -> list[str]`** — List all material names, optionally filtered by category.

**Material dataclass fields (16):**

| Field | Type | Unit | Description |
|-------|------|------|-------------|
| `name` | `str` | — | Material designation |
| `category` | `str` | — | Material family |
| `E` | `float` | GPa | Young's modulus |
| `Sy` | `float` | MPa | Yield strength |
| `Sut` | `float` | MPa | Ultimate tensile strength |
| `density` | `float` | kg/m³ | Mass density |
| `poisson_ratio` | `float` | — | Poisson's ratio |
| `G` | `float` | GPa | Shear modulus (auto-calculated) |
| `hardness_HB` | `float` | HB | Brinell hardness |
| `elongation` | `float` | % | Elongation at break |
| `Se_prime` | `float` | MPa | Endurance limit (unmodified) |
| `K_IC` | `float` | MPa√m | Fracture toughness |
| `thermal_conductivity` | `float` | W/(m·K) | Thermal conductivity |
| `CTE` | `float` | 1/K | Coefficient of thermal expansion |
| `specific_heat` | `float` | J/(kg·K) | Specific heat capacity |
| `melting_point` | `float` | K | Melting temperature |

### 1.3 Constants (`mechforge.core.constants`)

```python
from mechforge import PhysicalConstants
pc = PhysicalConstants()
print(pc.g)          # 9.80665 m/s²
print(pc.sigma_sb)   # 5.67e-8 W/(m²·K⁴)
```

### 1.4 Exceptions (`mechforge.core.exceptions`)

| Exception | When Raised |
|-----------|-------------|
| `MechForgeError` | Base exception |
| `MaterialNotFoundError` | Material not in database |
| `UnitError` | Unit conversion/mismatch |
| `ValidationError` | Input validation failure |
| `ConvergenceError` | Iterative solver failure |
| `GeometryError` | Invalid geometry |
| `LoadingError` | Invalid loading condition |
| `AnalysisError` | General analysis failure |
| `ReportError` | Report generation failure |
| `ConfigurationError` | Configuration issue |

---

## 2. Structural Module

### 2.1 Stress (`mechforge.structural.stress`)

**`StressState(sigma_x, sigma_y, tau_xy, sigma_z=0, tau_xz=0, tau_yz=0)`**

**`MohrsCircle(state: StressState)`**
- Properties: `sigma_1`, `sigma_2`, `sigma_3`, `tau_max`, `von_mises`

**`von_mises(sigma_x, sigma_y=0, tau_xy=0, sigma_z=0) -> float`**

**`max_shear(sigma_x, sigma_y=0, tau_xy=0) -> float`**

**`principal_stresses(sigma_x, sigma_y, tau_xy) -> tuple`**

**`stress_concentration_factor(geometry, D, d, r=None) -> float`**

### 2.2 Fatigue (`mechforge.structural.fatigue`)

**`FatigueAnalysis(material, surface_finish, loading_type, diameter, temperature, reliability, Kt, q)`**

Methods:
- `predict_life(sigma_max, sigma_min, criterion='goodman')` → `FatigueResult`
- `miners_rule(stress_blocks: list[tuple])` → cumulative damage `D`

### 2.3 Fracture (`mechforge.structural.fracture`)

- `stress_intensity_factor(geometry, sigma, a, W=None)`
- `paris_law_cycles(C, m, delta_sigma, a_initial, a_final, K_IC=None)`
- `critical_crack_length(geometry, sigma, K_IC)`

---

## 3. Machine Module

### 3.1 Shaft (`mechforge.machine.shaft`)

**`Shaft(length, diameter, torque, material, bending_moment=0, Kt_bending=1.0, Kt_torsion=1.0)`**

### 3.2 Gears (`mechforge.machine.gears`)

**`SpurGear(module, teeth, face_width, power, speed, material_hardness, quality_number=6, Ko=1.0, reliability=0.99)`**

### 3.3 Bearings (`mechforge.machine.bearings`)

**`BearingSelection(type, bore, radial_load, axial_load=0, speed=1000, desired_life_hours=10000, reliability=0.90)`**

### 3.4 Bolts (`mechforge.machine.bolts`)

**`BoltedJoint(bolt_diameter, grade, clamped_length, external_load, E_bolt=None, E_members=None, friction_coeff=0.15, n_factor=0.5)`**

### 3.5 Springs (`mechforge.machine.springs`)

**`HelicalSpring(wire_diameter, mean_coil_diameter, free_length, active_coils, material_Sut, material_G, end_type='squared_ground')`**

---

## 4. Fluids Module

### 4.1 Pipe Flow (`mechforge.fluids.pipe_flow`)

**`PipeFlow(diameter, length, flow_rate, roughness, fluid_density, fluid_viscosity, fittings=None, elevation_change=None)`**

Standalone: `reynolds_number()`, `friction_factor()`, `pressure_drop()`, `water_hammer()`

### 4.2 Pump Systems (`mechforge.fluids.pump_systems`)

**`PumpSystem(pipe_diameter, pipe_length, static_head, roughness, fluid_density, fluid_viscosity, K_minor=0, pump_efficiency=0.80)`**

### 4.3 Compressible Flow (`mechforge.fluids.compressible`)

- `isentropic_relations(Mach, gamma=1.4)`
- `normal_shock(M1, gamma=1.4)`
- `fanno_flow(Mach, gamma=1.4)`
- `rayleigh_flow(Mach, gamma=1.4)`

### 4.4 External Flow (`mechforge.fluids.external_flow`)

- `drag_force(Cd, area, velocity, density)`
- `lift_force(Cl, area, velocity, density)`
- `boundary_layer(x, velocity, density, viscosity)`

---

## 5. Thermal Module

### 5.1 Cycles (`mechforge.thermal.cycles`)

- `RankineCycle(boiler_pressure, condenser_pressure, turbine_efficiency, pump_efficiency, superheat_temp=None)`
- `BraytonCycle(pressure_ratio, T_inlet, T_max, compressor_efficiency, turbine_efficiency, gamma=1.4, cp=1.005)`
- `OttoCycle(compression_ratio, T_initial, p_initial, q_in, gamma=1.4, cv=0.718)`
- `DieselCycle(compression_ratio, cutoff_ratio, T_initial, p_initial, gamma=1.4, cv=0.718, cp=1.005)`

### 5.2 Heat Transfer (`mechforge.thermal.heat_transfer`)

- `conduction_resistance(thickness, area, conductivity, geometry='plane')`
- `convection_resistance(h, area)`
- `radiation_heat_flux(T_surface, T_surround, emissivity=0.9)`
- `fin_efficiency(fin_type, length, thickness, h, k)`
- `overall_heat_transfer(layers, h_inner, h_outer, area, T_hot, T_cold)`

### 5.3 Heat Exchangers (`mechforge.thermal.heat_exchangers`)

**`HeatExchanger(type, Th_in, Th_out, Tc_in, Tc_out, U, Q_duty)`**

---

## 6. Reports Module

### 6.1 Report Generator (`mechforge.reports.generator`)

**`ReportGenerator(title, project='', author='', company='', standard='')`**

Methods:
- `add_section(title, content)`
- `add_result(name, value, unit='', status='')`
- `add_table(headers, rows)`
- `to_text() -> str`
- `to_pdf(filename)` (requires reportlab)

---

*For more details, see the source code docstrings or the [README.md](../README.md).*
