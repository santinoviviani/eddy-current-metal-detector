"""Build notebooks/analysis.ipynb (run once, then execute it with jupyter nbconvert)."""
import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

cells = [
md("""# Metal detector: re-analysis and eddy-current model

Added in 2026; **not part of the original 2025 experiment**. The raw oscilloscope data were
lost; the curves were digitized from the high-resolution figures embedded in the report
(`tools/digitize.py`). The notebook

1. measures the frequency and amplitude of the coil signal for each sample,
2. models the oscillator of the circuit and the eddy currents in the samples
   (`src/eddy_model.py`),
3. explains why the mass of the aluminium did not matter and why the metals could not be
   told apart, and what would be needed to tell them apart."""),
code("""import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
from eddy_model import (RESISTIVITY, Colpitts, skin_depth, mu_eff_cylinder, mu_eff_tube,
                        inductance, equivalent_fill)

FIG, DATA = ROOT / "figures", ROOT / "data" / "digitized"
C_TXT, C_MUTED = "#191919", "#666666"
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "font.size": 11,
    "axes.edgecolor": C_MUTED, "xtick.color": C_MUTED, "ytick.color": C_MUTED,
    "axes.grid": True, "grid.color": "#e6e6e6", "axes.spines.top": False,
    "axes.spines.right": False, "lines.linewidth": 1.6, "legend.frameon": False})

load = lambda name: np.loadtxt(DATA / f"{name}.csv", delimiter=",", skiprows=2).T
sine = lambda t, A, f, p, c: A * np.sin(2 * np.pi * f * t + p) + c

def fit_sine(t, v):
    tt = np.linspace(t.min(), t.max(), 4096)
    vv = np.interp(tt, t, v) - v.mean()
    F = np.fft.rfftfreq(tt.size, tt[1] - tt[0])
    f0 = F[1:][np.abs(np.fft.rfft(vv * np.hanning(tt.size)))[1:].argmax()]
    best = None
    for ph in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        p, cov = curve_fit(sine, t, v, p0=[np.ptp(v) / 2, f0, ph, v.mean()], maxfev=20000)
        r = np.sqrt(np.mean((sine(t, *p) - v) ** 2))
        if best is None or r < best[1]:
            best = (p, r)
    p, r = best
    return abs(p[0]), p[1], r"""),
md("""## 1. Frequency and amplitude for each sample

The report measured the voltage across the coil (the input of the TL081). Each digitized
curve is fitted with a sine. The colours are the ones of the original figure."""),
code("""samples = {   # label: (file, colour in the original figure)
    "Empty coil": ("metals_empty", "#0000ff"),
    "Copper (cylinder)": ("metals_copper", "#ff0000"),
    "Gold (pen)": ("metals_gold", "#ffa500"),
    "Brass (cylinder)": ("metals_brass", "#000000"),
    "Silver (chain)": ("metals_silver", "#348abd"),
    "Aluminium, hollow": ("metals_aluminium_hollow", "#808080"),
}
fits = {k: fit_sine(*load(f)) for k, (f, _) in samples.items()}
fits["Aluminium, filled"] = fit_sine(*load("aluminium_aluminium_filled"))
fits["Aluminium, hollow (2nd run)"] = fit_sine(*load("aluminium_aluminium_hollow"))
A0, f0, _ = fits["Empty coil"]
print(f"{'sample':30s} {'f (kHz)':>8s} {'change':>8s} {'amplitude (V)':>14s} {'ratio':>6s}")
for k, (A, f, r) in fits.items():
    print(f"{k:30s} {f/1e3:8.2f} {100*(f/f0-1):+7.1f}% {A:14.2f} {A/A0:6.2f}")
osc_in = fit_sine(*load("oscillator_amplifier_input"))
osc_out = fit_sine(*load("oscillator_oscillator_output"))
print(f"\\nOscillator check (figure 3): input {osc_in[0]:.2f} V at {osc_in[1]/1e3:.2f} kHz; "
      f"output fundamental {osc_out[0]:.1f} V (square wave of about ±10 V)")"""),
code("""fig, ax = plt.subplots(figsize=(9, 4.8))
for k, (f, col) in samples.items():
    t, v = load(f)
    ax.plot(t * 1e6, v, color=col, lw=1.2, label=k)
ax.set_xlabel("Time (µs)"); ax.set_ylabel("Voltage across the coil (V)")
ax.set_title("Coil signal with each sample (digitized from the report)", loc="left")
ax.set_ylim(-5.2, 4.3)
ax.legend(loc="lower center", fontsize=9, ncol=3)
fig.tight_layout(); fig.savefig(FIG / "coil_signal_by_sample.png")

names = [k for k in fits if k != "Empty coil" and "2nd" not in k]
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
y = np.arange(len(names))
ax[0].barh(y, [100 * (fits[k][1] / f0 - 1) for k in names], color="#257de0", height=0.6)
ax[0].axvline(0, color=C_TXT, lw=0.8); ax[0].set_xlabel("Frequency change (%)")
ax[1].barh(y, [fits[k][0] / A0 for k in names], color="#257de0", height=0.6)
ax[1].axvline(1, color=C_TXT, lw=0.8); ax[1].set_xlabel("Amplitude / amplitude with empty coil")
ax[0].set_yticks(y, names); ax[0].invert_yaxis()
for a in ax: a.grid(axis="y", visible=False)
fig.suptitle("Effect of each sample on the oscillator", x=0.01, ha="left")
fig.tight_layout(); fig.savefig(FIG / "change_by_sample.png")"""),
md("""Every sample lowers the amplitude. Aluminium raises the frequency by about 20 %; the
others change it by only 2–4 %. Silver is the odd one: it *lowers* the frequency, which eddy
currents alone cannot do (they always reduce the inductance). The two aluminium pieces give
almost the same result, and the hollow one measured in two different runs gives the same
frequency to 0.1 %, a good sign for the reproducibility of the setup."""),
md("""## 2. The oscillator

The network $R_v$–$C_1$–$L$–$C_2$–$R_3$ is a Colpitts tank driven by an inverting op-amp
stage, and the circuit oscillates where the network turns the phase by 180°."""),
code("""osc = Colpitts()
L_nom = 2.9e-3
f_nom, _ = osc.oscillate(lambda f: L_nom)
print(f"With the nominal L = 2.9 mH: {f_nom/1e3:.1f} kHz "
      f"(textbook formula: {osc.ideal_frequency(L_nom)/1e3:.1f} kHz)")
L0 = osc.calibrate_L0(f0)
_, A_pred = osc.oscillate(lambda f: L0)
print(f"Measured: {f0/1e3:.2f} kHz  ->  the coil behaves as L0 = {L0*1e3:.2f} mH")
print(f"Predicted coil voltage with L0: {A_pred:.2f} V (measured {A0:.2f} V)")"""),
md("""With the nominal values the circuit should oscillate at about 15 kHz, but every figure of
the report shows 31.6 kHz. The coil must have been about 0.66 mH rather than the 2.9 mH marked on it (or the
capacitors smaller than nominal). From here on the model uses $L_0 = 0.66$ mH, calibrated with
the empty coil; with it, the predicted coil voltage (4.0 V) is close to the measured one
(3.5 V)."""),
md("""## 3. Skin depth: why the metal does not matter

At the operating frequency the field only penetrates the metal down to the skin depth
$\\delta = \\sqrt{2\\rho/(\\omega\\mu_0)}$."""),
code("""for m, rho in RESISTIVITY.items():
    print(f"{m:10s}: rho = {rho*1e8:4.2f}e-8 Ohm m, skin depth at {f0/1e3:.1f} kHz = "
          f"{skin_depth(rho, f0)*1e3:.2f} mm")

fs = np.logspace(1, 6, 400)
a = 5e-3
cols = {"silver": "#348abd", "copper": "#ff0000", "gold": "#ffa500",
        "aluminium": "#808080", "brass": "#000000"}
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2), sharex=True)
for m, rho in RESISTIVITY.items():
    mu = mu_eff_cylinder(a, rho, fs)
    ax[0].semilogx(fs, 1 - mu.real, color=cols[m], label=m.capitalize())
    ax[1].semilogx(fs, -mu.imag, color=cols[m])
for x in ax:
    x.axvline(f0, color=C_MUTED, ls="--", lw=1)
    x.set_xlabel("Frequency (Hz)")
ax[0].text(f0 * 1.15, 0.05, "detector", color=C_MUTED, fontsize=9)
ax[0].set_ylabel("Fraction of the field expelled"); ax[0].legend(loc="upper left")
ax[0].set_title("Inductive effect (frequency shift)", loc="left")
ax[1].set_ylabel("Loss (imaginary part)"); ax[1].set_title("Resistive effect (amplitude drop)", loc="left")
fig.suptitle("Solid cylinders of 5 mm radius in the coil", x=0.01, ha="left")
fig.tight_layout(); fig.savefig(FIG / "eddy_response_vs_frequency.png")

print("\\nFrequency of maximum loss for a 5 mm cylinder (a fingerprint of the metal):")
for m, rho in RESISTIVITY.items():
    mu = mu_eff_cylinder(a, rho, fs)
    print(f"  {m:10s}: {fs[np.argmin(mu.imag)]:6.0f} Hz")"""),
md("""At 31.6 kHz the skin depth is 0.4–0.8 mm for all these metals, much smaller than the
samples. Every one of them then behaves almost as a perfect conductor: it expels the field
from its interior, and what matters is the area it blocks, not what it is made of. That is
why the metals could not be told apart. Below a few kHz the curves separate, and the
frequency at which the loss peaks depends directly on the resistivity: a detector working
at lower frequency, or one that also measured the phase (the loss), could tell the metals
apart."""),
md("""## 4. Aluminium: frequency, amplitude and the hollow piece"""),
code("""rho = RESISTIVITY["aluminium"]
r_al = np.sqrt(62.9e-3 / 2700 / 0.08 / np.pi)               # filled: mass, density, height 8 cm
t_wall = 5.83e-3 / 2700 / 0.08 / (2 * np.pi * r_al)          # hollow: same outer radius (assumed)
print(f"Filled piece: radius {r_al*1e3:.1f} mm; hollow piece: wall about {t_wall*1e3:.2f} mm "
      f"(skin depth {skin_depth(rho, f0)*1e3:.2f} mm)")

def run(eta, mu_fun):
    return osc.oscillate(lambda f: inductance(L0, eta, mu_fun(f)))

target = fits["Aluminium, filled"][1]
etas = np.linspace(0.2, 0.4, 41)
f_eta = np.array([run(e, lambda f: mu_eff_cylinder(r_al, rho, f))[0] for e in etas])
eta_al = np.interp(target, f_eta, etas)
f_s, A_s = run(eta_al, lambda f: mu_eff_cylinder(r_al, rho, f))
f_h, A_h = run(eta_al, lambda f: mu_eff_tube(r_al, t_wall, rho, f))
print(f"Fill factor that reproduces the filled piece: {eta_al:.2f} "
      f"(sample radius / coil radius ~ {np.sqrt(eta_al):.2f})")
print(f"Filled: model {f_s/1e3:.2f} kHz, {A_s:.2f} V   | measured {target/1e3:.2f} kHz, "
      f"{fits['Aluminium, filled'][0]:.2f} V")
print(f"Hollow: model {f_h/1e3:.2f} kHz, {A_h:.2f} V   | measured "
      f"{fits['Aluminium, hollow'][1]/1e3:.2f} kHz, {fits['Aluminium, hollow'][0]:.2f} V")

ts = np.logspace(-5.3, -2, 200)
excl = [1 - abs(mu_eff_tube(r_al, t, rho, f0)) for t in ts]
fig, ax = plt.subplots(figsize=(7.5, 4))
ax.semilogx(ts * 1e3, excl, color="#257de0")
ax.axhline(1 - abs(mu_eff_cylinder(r_al, rho, f0)), color=C_TXT, ls="--", lw=1)
ax.text(0.006, 0.965, "solid cylinder", color=C_TXT, fontsize=9)
ax.plot(t_wall * 1e3, 1 - abs(mu_eff_tube(r_al, t_wall, rho, f0)), "o", color="#f47230", ms=8)
ax.annotate("hollow piece", (t_wall * 1e3, 1 - abs(mu_eff_tube(r_al, t_wall, rho, f0))),
            xytext=(0.02, 0.75), arrowprops=dict(arrowstyle="-", color=C_MUTED))
ax.set_xlabel("Wall thickness (mm)"); ax.set_ylabel("Fraction of the field kept out")
ax.set_title(f"Aluminium tube of {r_al*1e3:.1f} mm radius at {f0/1e3:.1f} kHz", loc="left")
ax.set_ylim(0, 1.02)
fig.tight_layout(); fig.savefig(FIG / "hollow_vs_filled.png")"""),
md("""A single fill factor (the sample's cross-section is about a third of the coil's) reproduces
the 20 % frequency jump of the aluminium. The model also predicts that the hollow piece,
with a wall of only about 0.45 mm, keeps the field out almost as well as the solid one: a
thin tube shields well because what matters is the product of its radius and wall thickness
compared with $\\delta^2$. That is why the mass did not matter, a conclusion of the report that
now has a physical explanation. The model even gives the small difference between the two
pieces (37.9 vs 37.5 kHz) with the right sign, although with this many approximations that
part of the agreement may be partly luck.

The model explains the frequency but not the whole drop in amplitude: it predicts about
3.2 V, and the measurement gave 1.6–1.9 V. Something else reduced the amplitude, perhaps the
way the op-amp saturates, which the model does not include."""),
md("""## 5. The small samples"""),
code("""for k in ["Copper (cylinder)", "Gold (pen)", "Brass (cylinder)", "Silver (chain)"]:
    A, f, _ = fits[k]
    eta = equivalent_fill(f / f0)
    print(f"{k:20s}: frequency {100*(f/f0-1):+5.1f}%  -> equivalent fill {eta:+.3f}; "
          f"amplitude ratio {A/A0:.2f}")"""),
md("""The copper and brass cylinders and the gold pen raise the frequency by 2.6–3.8 %, which
corresponds to blocking only 5–7 % of the coil's cross-section: they were much smaller than
the aluminium pieces. The gold of the pen is probably only a thin layer over another metal,
much thinner than the skin depth, so the coil mostly sees the metal underneath. The silver chain lowers the frequency, something eddy currents cannot
do; a small steel part, such as the spring of the clasp, would explain it, but this cannot be
checked. The chain also gives the largest amplitude drop among the small samples, consistent
with thin wires of about the skin depth, where the loss is largest."""),
md("""## Summary

| | Original report | This re-analysis |
|---|---|---|
| Effect of the mass | none (hollow vs filled aluminium) | expected: a 0.45 mm aluminium wall already keeps the field out |
| Telling metals apart | not possible, except aluminium | at 31.6 kHz every metal acts as a perfect conductor; what matters is the area blocked. Aluminium stood out because the piece was large |
| How to tell them apart | — | work at lower frequency, or measure the loss (phase), whose peak frequency depends on the resistivity |
| Oscillator frequency | — | 31.6 kHz measured vs 15 kHz expected with the nominal components |"""),
]

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "notebooks/analysis.ipynb")
print("notebook written")
