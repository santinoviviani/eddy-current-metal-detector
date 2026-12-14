"""Digitize the oscilloscope figures of the original report.

The raw data of this experiment were not preserved. The figures embedded in
the report PDF are high-resolution (about 2350 x 1690 px), so the curves can be
extracted by colour with good precision. Axis calibration uses the grid lines
(detected automatically, values hard-coded below).

Usage:
    python tools/digitize.py <folder with the figures> <output folder>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def load(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(int)


def lin(p, p0, p1, v0, v1):
    return v0 + (np.asarray(p, float) - p0) * (v1 - v0) / (p1 - p0)


def trace(img, rgb, box, exclude=(), tol=40):
    """Median row of the pixels of colour `rgb` for each column inside `box`."""
    x0, x1, y0, y1 = box
    d = np.sqrt(((img - np.array(rgb)) ** 2).sum(axis=2))
    m = d < tol
    for (r0, r1, c0, c1) in exclude:
        m[r0:r1, c0:c1] = False
    cols, rows = [], []
    for c in range(x0, x1):
        r = np.nonzero(m[y0:y1, c])[0]
        if r.size:
            cols.append(c)
            rows.append(np.median(r) + y0)
    return np.array(cols, float), np.array(rows, float)


# figure -> (file, x calibration, y calibration, plot box, legend box, curves)
# calibrations are (pixel0, pixel1, value0, value1)
FIGURES = {
    "metals": dict(
        file="metals_original.png",
        x=(144, 2313.5, 0, 8e-5), y=(827, 36, 0, 4),
        box=(146, 2312, 22, 1558), legend=[(1300, 1558, 146, 700)],
        curves={"empty": (0, 0, 255), "copper": (255, 0, 0), "silver": (52, 138, 189),
                "gold": (255, 165, 0), "brass": (0, 0, 0), "aluminium_hollow": (128, 128, 128)}),
    "aluminium": dict(
        file="aluminium_hollow_vs_filled_original.png",
        x=(283, 2259, 0, 8e-5), y=(859, 159, 0, 2.0),
        box=(185, 2352, 22, 1556), legend=[(22, 200, 1700, 2352)],
        curves={"aluminium_hollow": (255, 0, 0), "aluminium_filled": (0, 0, 255)}),
    "oscillator": dict(
        file="oscillator_signals_original.png",
        x=(1217, 1525, 0, 5e-5), y=(816, 143, 0, 10),
        box=(172, 2339, 22, 1556), legend=[(680, 860, 172, 900)],
        curves={"amplifier_input": (0, 0, 255), "oscillator_output": (255, 0, 0)}),
}


def despike(t, v, window=15, threshold=0.4):
    """Drop isolated points far from the running median (stray pixels of
    another curve, a grid line or a label that matched the colour)."""
    pad = window // 2
    vp = np.pad(v, pad, mode="edge")
    med = np.array([np.median(vp[i:i + window]) for i in range(v.size)])
    keep = np.abs(v - med) < threshold
    return t[keep], v[keep]


def lowpass_points(src):
    """lowpass_response_original.png: blue markers -> (frequency Hz, amplitude V)."""
    img = load(src)
    m = (img[..., 2] > 180) & (img[..., 0] < 80) & (img[..., 1] < 80)
    m[20:140, 1900:2317] = False                       # legend
    from scipy import ndimage
    lab, n = ndimage.label(m)
    pts = ndimage.center_of_mass(m, lab, range(1, n + 1))
    pts = [(c, r) for r, c in pts if (lab == 0).sum() > 0]
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    pts = [p for p, s in zip(pts, sizes) if s > 50]
    f = lin([p[0] for p in pts], 248, 2221, 0, 20000)
    v = lin([p[1] for p in pts], 306, 1326, 0.6, 0.2)
    order = np.argsort(f)
    return np.column_stack([f[order], v[order]])


def main(src_dir, out_dir):
    src_dir, out_dir = Path(src_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    note = "# Digitized from a figure of the original report (raw data not available).\n"
    for fig, spec in FIGURES.items():
        img = load(src_dir / spec["file"])
        for name, rgb in spec["curves"].items():
            cols, rows = trace(img, rgb, spec["box"], spec["legend"])
            t = lin(cols, *spec["x"])
            v = lin(rows, *spec["y"])
            t, v = despike(t, v)
            np.savetxt(out_dir / f"{fig}_{name}.csv", np.column_stack([t, v]), delimiter=",",
                       fmt="%.6g", header=note + "time_s,voltage_V", comments="")
    np.savetxt(out_dir / "lowpass_response.csv", lowpass_points(src_dir / "lowpass_response_original.png"),
               delimiter=",", fmt="%.5g", header=note + "frequency_Hz,amplitude_V", comments="")
    print("written to", out_dir)


if __name__ == "__main__":
    main(*sys.argv[1:3])
