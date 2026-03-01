# Contributing to MechForge

Thank you for your interest in contributing to **MechForge**! This document provides guidelines and best practices for contributing to the project.

## 📋 Table of Contents

- [Code of Conduct](#code-of-conduct)
- [How to Contribute](#how-to-contribute)
- [Development Setup](#development-setup)
- [Project Structure](#project-structure)
- [Coding Standards](#coding-standards)
- [Testing Requirements](#testing-requirements)
- [Pull Request Process](#pull-request-process)
- [Adding a New Module](#adding-a-new-module)
- [Adding Materials](#adding-materials)
- [Reporting Bugs](#reporting-bugs)

---

## Code of Conduct

- Be respectful, inclusive, and constructive.
- Focus on technical merit and engineering accuracy.
- Cite references (textbooks, standards) for formulas and correlations.

---

## How to Contribute

### Types of Contributions Welcome

| Type | Description |
|------|-------------|
| 🐛 **Bug Fixes** | Fix incorrect calculations, unit errors, edge cases |
| ✨ **New Features** | New analysis modules, functions, or capabilities |
| 📚 **Documentation** | Improve README, API docs, add examples |
| 🧪 **Tests** | Add unit tests, edge case tests, validation tests |
| 🗃️ **Materials** | Add new materials with verified properties |
| 🔬 **Validation** | Compare results with textbook/FEA/experimental data |
| ♻️ **Refactoring** | Improve code quality, performance, readability |

---

## Development Setup

### Prerequisites

- **Python** ≥ 3.10
- **Git**
- **pip** (latest version)

### Setup Steps

```bash
# 1. Fork the repository on GitHub
# 2. Clone your fork
git clone https://github.com/YOUR_USERNAME/mechforge.git
cd mechforge

# 3. Create a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 4. Install in development mode
pip install -e ".[dev]"

# 5. Verify installation
python -c "import mechforge; print(mechforge.__version__)"
pytest tests/ -v
```

---

## Project Structure

```
mechforge/
├── mechforge/              # Source code
│   ├── __init__.py         # Public API exports
│   ├── core/               # Foundation (materials, units, constants)
│   ├── structural/         # Stress, fatigue, fracture, beams
│   ├── machine/            # Shafts, gears, bearings, bolts, springs
│   ├── fluids/             # Pipe flow, pumps, compressible, external
│   ├── thermal/            # Cycles, heat transfer, heat exchangers
│   └── reports/            # Report generation
├── tests/                  # Unit tests (mirror source structure)
├── test/                   # Complex integration test problems
├── docs/                   # Documentation
├── pyproject.toml          # Build configuration
├── README.md               # Main documentation
└── CONTRIBUTING.md         # This file
```

---

## Coding Standards

### General Rules

1. **Unit Awareness**: All physical quantities MUST support Pint units
2. **Type Hints**: Use type hints on all public functions
3. **Docstrings**: Google-style docstrings for all public functions/classes
4. **Validation**: Validate inputs using `core.validators`
5. **Exceptions**: Use domain-specific exceptions from `core.exceptions`

### Docstring Template

```python
def my_function(param1: float, param2: str = "default") -> dict:
    """Brief description of the function.

    Longer description explaining the engineering context,
    applicable standards, and any assumptions.

    Args:
        param1: Description with units [MPa].
        param2: Description with valid options.

    Returns:
        Dictionary with keys:
            - 'result_1': Description [unit]
            - 'result_2': Description [unit]

    Raises:
        MechForgeError: If inputs are invalid.

    References:
        - Shigley's Machine Design, 11th Ed., Chapter X
        - ASME B106.1M-1985

    Example:
        >>> result = my_function(100.0, "option_a")
        >>> print(result['result_1'])
        42.0
    """
```

### Naming Conventions

| Element | Convention | Example |
|---------|-----------|---------|
| Modules | `snake_case` | `pipe_flow.py` |
| Classes | `PascalCase` | `PipeFlow`, `StressState` |
| Functions | `snake_case` | `von_mises()`, `stress_intensity_factor()` |
| Constants | `UPPER_CASE` | `BOLTZMANN_CONSTANT` |
| Variables | `snake_case` | `bending_stress`, `safety_factor` |

### Handling Units (Pint)

```python
from mechforge.core.units import Q, ureg

# Accept both plain numbers and Pint Quantities
def pressure_drop(diameter, length, velocity):
    # Convert to base units internally
    if hasattr(diameter, 'magnitude'):
        d = diameter.to('m').magnitude
    else:
        d = diameter  # Assume SI

    # Return with units
    return Q(result, 'Pa')
```

### Boolean Check for Pint Quantities

⚠️ **CRITICAL**: Never use `if quantity:` for Pint quantities — use `if quantity is not None:` instead. Pint Quantities raise errors on boolean evaluation.

```python
# ❌ WRONG — will crash with Pint
if superheat_temp:
    do_something()

# ✅ CORRECT
if superheat_temp is not None:
    do_something()
```

---

## Testing Requirements

### Running Tests

```bash
# All tests
pytest tests/ -v

# Single module
pytest tests/test_shaft.py -v

# With coverage
pytest tests/ -v --cov=mechforge --cov-report=html
```

### Writing Tests

```python
import pytest
from mechforge.machine.shaft import Shaft
from mechforge import get_material, Q

class TestShaft:
    """Test suite for Shaft class."""

    def setup_method(self):
        """Common test fixtures."""
        self.steel = get_material("AISI 4340")

    def test_basic_analysis(self):
        """Test basic shaft analysis with known values."""
        shaft = Shaft(
            length=Q(500, 'mm'), diameter=Q(50, 'mm'),
            torque=Q(200, 'N*m'), material=self.steel,
            bending_moment=Q(500, 'N*m')
        )
        result = shaft.analyze()
        assert result.safety_factor > 1.0
        assert result.bending_stress > 0

    def test_edge_case_zero_torque(self):
        """Test shaft with pure bending (no torque)."""
        # ... test implementation

    def test_invalid_input_raises(self):
        """Test that invalid inputs raise appropriate errors."""
        with pytest.raises(ValueError):
            Shaft(length=Q(-100, 'mm'), ...)
```

### Test Coverage Goals

| Module | Minimum Coverage |
|--------|-----------------|
| `core/` | 95% |
| `structural/` | 90% |
| `machine/` | 85% |
| `fluids/` | 85% |
| `thermal/` | 85% |
| `reports/` | 80% |

---

## Pull Request Process

1. **Create an issue** first (for features) or reference an existing one
2. **Fork** the repository
3. **Create a feature branch**: `git checkout -b feature/your-feature`
4. **Make your changes** following the coding standards
5. **Add/update tests** — PRs without tests will not be merged
6. **Run tests**: `pytest tests/ -v` — all must pass
7. **Update documentation** (README, docstrings, etc.)
8. **Submit a PR** with a clear description of changes

### PR Checklist

- [ ] Tests pass (`pytest tests/ -v`)
- [ ] New code has docstrings
- [ ] Type hints added
- [ ] No new linting errors
- [ ] README/docs updated if needed
- [ ] Engineering references cited for new formulas

---

## Adding a New Module

### Step-by-Step Guide

1. **Create the module file:**
   ```
   mechforge/domain/new_module.py
   ```

2. **Create the test file:**
   ```
   tests/test_new_module.py
   ```

3. **Export from `__init__.py`:**
   ```python
   from mechforge.domain.new_module import NewClass
   ```

4. **Add to README.md:**
   - Module table
   - API reference section
   - Quick start example

5. **Write a solved problem** (in `test/`) demonstrating real-world use

---

## Adding Materials

Materials are defined in `mechforge/core/materials.py`. To add a new material:

```python
Material(
    name="Your Material Name",
    category="category_name",
    E=200.0,              # Young's modulus [GPa]
    Sy=350.0,             # Yield strength [MPa]
    Sut=500.0,            # Ultimate tensile strength [MPa]
    density=7850.0,       # Density [kg/m³]
    poisson_ratio=0.30,   # Poisson's ratio [-]
    hardness_HB=150,      # Brinell hardness [HB]
    elongation=20.0,      # Elongation at break [%]
    Se_prime=250.0,       # Endurance limit [MPa]
    K_IC=50.0,            # Fracture toughness [MPa·√m]
    thermal_conductivity=50.0,  # [W/(m·K)]
    CTE=12e-6,            # Coefficient of thermal expansion [1/K]
    specific_heat=500.0,  # Specific heat [J/(kg·K)]
    melting_point=1700.0, # Melting point [K]
)
```

**Requirements:**
- All property values must come from reputable sources
- Cite the source in a comment
- At minimum: `E`, `Sy`, `Sut`, `density`, `poisson_ratio` are required

---

## Reporting Bugs

When reporting a bug, include:

1. **MechForge version** (`mechforge.__version__`)
2. **Python version** (`python --version`)
3. **OS** (Windows/macOS/Linux)
4. **Minimal reproduction code**
5. **Expected vs actual result**
6. **Reference** (textbook/standard) for expected result

### Bug Report Template

```markdown
**MechForge Version:** 0.1.0
**Python Version:** 3.12.9
**OS:** Windows 11

**Description:**
Brief description of the bug.

**Code to Reproduce:**
```python
from mechforge import ...
# minimal code
```

**Expected Result:** (with reference)
**Actual Result:**
**Reference:** Shigley's 11th Ed., Example 6-1
```

---

## Questions?

- Open an issue on GitHub
- Email: bsme2249@pieas.edu.pk

---

*Thank you for helping make MechForge better for the entire mechanical engineering community! ⚙️*
