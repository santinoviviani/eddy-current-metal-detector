"""Eddy currents in a metal sample inside the detector coil, and their effect
on the Colpitts oscillator of the original circuit.

Added in 2026; not part of the original experiment.

A conducting cylinder of radius a inside a long coil, in an axial field that
oscillates at angular frequency w, carries eddy currents that push the field
out of its interior. Its effective relative permeability is (e.g. Landau &
Lifshitz, *Electrodynamics of Continuous Media*, section 59)

    mu_eff = 2 J1(k a) / (k a J0(k a)),     k = (1 - i) / delta,

where delta = sqrt(2 rho / (w mu0)) is the skin depth. mu_eff -> 1 when
delta >> a (the field goes through) and mu_eff -> 0 when delta << a (the field
is expelled). The imaginary part measures the power lost in the metal.

If the sample fills a fraction eta of the coil's cross-section, the coil's
inductance becomes L = L0 [1 + eta (mu_eff - 1)].
"""
import numpy as np
from scipy.optimize import brentq
from scipy.special import jv

MU0 = 4e-7 * np.pi

# Room-temperature resistivities (Ohm m), typical handbook values.
# Brass and the alloys used in jewellery vary with composition.
RESISTIVITY = {
    "silver": 1.59e-8,
    "copper": 1.68e-8,
    "gold": 2.44e-8,
    "aluminium": 2.65e-8,
    "brass": 7.0e-8,
}


def skin_depth(rho, f):
    """Skin depth (m) of a non-magnetic metal of resistivity rho at frequency f."""
    return np.sqrt(2 * rho / (2 * np.pi * f * MU0))


def mu_eff_cylinder(a, rho, f):
    """Effective relative permeability of a solid cylinder of radius a."""
    x = (1 - 1j) * a / skin_depth(rho, f)
    return 2 * jv(1, x) / (x * jv(0, x))


def mu_eff_tube(a, t, rho, f):
    """Thin-walled tube (outer radius a, wall t << a): fraction of the field that
    reaches the inside, H_in / H_out = 1 / (cosh(k t) + (k a / 2) sinh(k t)),
    with k = (1 + i) / delta. The flux through the thin wall itself is neglected."""
    k = (1 + 1j) / skin_depth(rho, f)
    return 1 / (np.cosh(k * t) + 0.5 * k * a * np.sinh(k * t))


def inductance(L0, eta, mu_eff):
    """Coil inductance (complex: the imaginary part is the eddy-current loss)."""
    return L0 * (1 + eta * (mu_eff - 1))


# ----------------------------------------------------------------------------
# The oscillator of the original circuit
# ----------------------------------------------------------------------------
class Colpitts:
    """Pi network Rv - C1 - L - C2 - R3 driven by an inverting op-amp stage.

    The circuit oscillates at the frequency where the network turns the phase
    by 180 degrees (the inverting amplifier adds the other 180). Component
    values are those of the report.
    """

    def __init__(self, Rv=608, C1=220e-9, C2=47e-9, R3=1000, drive=12.4):
        self.Rv, self.C1, self.C2, self.R3 = Rv, C1, C2, R3
        self.drive = drive          # amplitude of the fundamental at the op-amp output (V)

    def tank_voltage(self, f, L):
        """Voltage across C2 (the amplifier input) per volt at the op-amp output."""
        w = 2 * np.pi * f
        zc1, zc2, zl = 1 / (1j * w * self.C1), 1 / (1j * w * self.C2), 1j * w * L
        zb = 1 / (1 / zc2 + 1 / self.R3)
        zbranch = zl + zb
        za = 1 / (1 / zc1 + 1 / zbranch)
        va = za / (self.Rv + za)
        return va * zb / zbranch

    def oscillate(self, L_of_f, f_range=(5e3, 120e3)):
        """Frequency (Hz) and amplitude at the amplifier input (V).

        L_of_f: function f -> (complex) inductance.
        """
        g = lambda f: np.imag(self.tank_voltage(f, L_of_f(f)))
        fs = np.linspace(*f_range, 3000)
        v = np.array([g(f) for f in fs])
        i = np.nonzero(np.sign(v[:-1]) != np.sign(v[1:]))[0][0]
        f = brentq(g, fs[i], fs[i + 1])
        return f, self.drive * abs(self.tank_voltage(f, L_of_f(f)))

    def ideal_frequency(self, L):
        """Textbook Colpitts frequency, 1 / (2 pi sqrt(L C1 C2 / (C1 + C2)))."""
        cs = self.C1 * self.C2 / (self.C1 + self.C2)
        return 1 / (2 * np.pi * np.sqrt(L * cs))

    def calibrate_L0(self, f_measured):
        """Inductance that makes the empty circuit oscillate at f_measured."""
        return brentq(lambda L: self.oscillate(lambda f: L)[0] - f_measured, 2e-4, 5e-3)


def equivalent_fill(f_ratio):
    """Fill factor of a perfect conductor (mu_eff = 0) that raises an LC
    frequency by f_ratio, using f proportional to L^-1/2."""
    return 1 - 1 / np.asarray(f_ratio) ** 2
