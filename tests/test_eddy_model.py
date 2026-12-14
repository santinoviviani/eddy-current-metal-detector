"""Checks for src/eddy_model.py. Run with: python -m pytest"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eddy_model import (RESISTIVITY, Colpitts, equivalent_fill, mu_eff_cylinder,  # noqa: E402
                        mu_eff_tube, skin_depth)


def test_skin_depth_of_copper_at_mains_frequency():
    assert skin_depth(RESISTIVITY["copper"], 50) == pytest.approx(9.2e-3, rel=0.02)


def test_cylinder_limits():
    rho = RESISTIVITY["aluminium"]
    assert mu_eff_cylinder(1e-3, rho, 1.0) == pytest.approx(1, abs=1e-3)       # field goes through
    assert abs(mu_eff_cylinder(1e-2, rho, 1e7)) < 0.01                          # field expelled


def test_cylinder_never_increases_inductance():
    f = np.logspace(1, 6, 200)
    assert np.all(mu_eff_cylinder(5e-3, RESISTIVITY["copper"], f).real <= 1 + 1e-12)


def test_thick_tube_shields_like_solid():
    rho, f, a = RESISTIVITY["aluminium"], 31.6e3, 9.6e-3
    assert abs(mu_eff_tube(a, 3e-3, rho, f)) < 0.01


def test_colpitts_matches_textbook_formula_for_light_loading():
    osc = Colpitts(Rv=1.0, R3=1e9)
    L = 1e-3
    f, _ = osc.oscillate(lambda f: L)
    assert f == pytest.approx(osc.ideal_frequency(L), rel=0.01)


def test_equivalent_fill():
    assert equivalent_fill(1.0) == pytest.approx(0)
    assert equivalent_fill(np.sqrt(2)) == pytest.approx(0.5)
