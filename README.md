# Detecting non-magnetic metals with eddy currents

[Versión en español](README.es.md)

A common metal detector finds iron easily because iron is magnetic. Copper, aluminium, gold or silver are not, so they need a different trick: an alternating magnetic field induces eddy currents in them, and those currents push the field back out of the metal. If the field is the one inside a coil, the coil's inductance drops, and if that coil is part of an oscillator, its frequency goes up.

In this lab project we built a detector on that principle: a Colpitts oscillator whose coil is the sensor, followed by a mixer and a low-pass filter. We tried it with aluminium, copper and brass cylinders, a gold pen and a silver neck chain, and we also built a version in which an LED lights up when a metal goes into the coil.

The experiment was part of *Laboratorio 4* (B.Sc. in Physics, Universidad de Buenos Aires) in July 2025, and I did it together with Francisco Maresca and Lucas Virzi; the three of us shared every part of the work. In 2026 I came back to it: I measured the frequency and amplitude for every sample from the report figures and wrote a model of the eddy currents in the samples. In short, the model explains both of the report's main observations, that the mass of the aluminium did not matter and that the metals could not be told apart, and shows what it would take to tell them apart ([see below](#revisiting-the-project-in-2026)).

![Change in frequency and amplitude of the oscillator for each sample](figures/change_by_sample.png)

## The circuit

![Colpitts oscillator](figures/circuit_oscillator_en.png)

The oscillator is a Colpitts: the network $C_1 = 220\ \mathrm{nF}$, $L$ and $C_2 = 47\ \mathrm{nF}$ turns the phase of the signal by 180°, and an inverting amplifier built with a TL081 adds the other 180° and makes up for the losses. Two diodes in anti-parallel in the feedback path limit the gain once the signal grows. The coil $L$ is the sensor: the samples go inside it. The whole circuit runs on ±15 V.

![Mixer and low-pass filter](figures/circuit_mixer_filter_en.png)

The oscillator signal is added through resistors to a 1 MHz, 1 Vpp sine from a function generator. A 1N4148 diode cuts the negative half, and a second-order RC low-pass filter keeps the slow part of the signal, which can go to a speaker or an oscilloscope. Replacing that diode with an LED gives a detector that lights up when a metal goes into the coil.

We measured the voltage across the coil with an oscilloscope: with the coil empty, then with two aluminium pieces 8 cm long (one hollow, 5.83 g, and one filled, 62.9 g) that fully cover the 4 cm coil, and then with the other samples.

## What we found

![Signal across the coil with each sample](figures/coil_signal_by_sample.png)

Every sample lowered the amplitude, and that is what made the detector work. Aluminium also raised the frequency by about 20%; the other metals changed it by only a few percent. The two aluminium pieces, one ten times heavier than the other, gave almost the same signal, so we concluded that the mass did not matter. And apart from aluminium, we could not tell the metals apart from the signal.

| Sample | Frequency | Change | Amplitude ratio |
|---|---|---|---|
| Empty coil | 31.64 kHz | | 1.00 |
| Copper cylinder | 32.46 kHz | +2.6% | 0.87 |
| Gold pen | 32.53 kHz | +2.8% | 0.77 |
| Brass cylinder | 32.83 kHz | +3.8% | 0.80 |
| Silver chain | 30.71 kHz | −2.9% | 0.62 |
| Aluminium, hollow | 37.92 kHz | +19.9% | 0.44 |
| Aluminium, filled | 37.46 kHz | +18.4% | 0.53 |

## Revisiting the project in 2026

The raw oscilloscope data were lost, but the figures inside the report PDF are high-resolution, so I extracted the curves from them ([`tools/digitize.py`](tools/digitize.py), output in [`data/digitized`](data/digitized)) and fitted a sine to each one to get the numbers in the table. The hollow aluminium piece appears in two different figures, and both give the same frequency to within 0.1%. The full analysis is in [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb), and the model in [`src/eddy_model.py`](src/eddy_model.py), with [tests](tests/).

### Why the metal didn't matter

An alternating field only gets into a metal down to the skin depth, $\delta = \sqrt{2\rho/(\omega\mu_0)}$, where $\rho$ is the resistivity and $\omega$ the angular frequency. At our 31.6 kHz, $\delta$ is 0.36 mm for silver, 0.37 mm for copper, 0.44 mm for gold, 0.46 mm for aluminium and about 0.75 mm for brass. All our samples were much thicker than that, so all of them behaved almost like perfect conductors: they kept the field out of their interior, and what set the effect was how much of the coil they blocked, not what they were made of.

For a cylinder of radius $a$, the field inside follows from the solution with Bessel functions,

$$\mu_{eff} = \frac{2 J_1(ka)}{ka\ J_0(ka)}, \qquad k = \frac{1-i}{\delta}$$

and if the sample covers a fraction $\eta$ of the coil's cross-section, the inductance becomes $L = L_0 [1 + \eta (\mu_{eff} - 1)]$. The real part of $\mu_{eff}$ shifts the frequency; the imaginary part is the power lost in the metal, which lowers the amplitude.

![Eddy-current response of 5 mm cylinders vs frequency](figures/eddy_response_vs_frequency.png)

At the detector's frequency (dashed line) all the curves are already together. They separate below a few kHz, and the frequency at which the loss peaks depends directly on the resistivity: for 5 mm cylinders it is about 0.5 kHz for silver and copper, 0.8 kHz for gold and aluminium and 2.3 kHz for brass. A detector working at those frequencies, or one that measured the loss (the phase) as well as the frequency, could tell the metals apart. That is what the detectors that discriminate metals do.

### Why the mass didn't matter

The model reproduces the aluminium's 20% jump with a single parameter, $\eta \approx 0.30$: the piece covered about a third of the coil's cross-section. From the masses and the 8 cm length, the filled piece has a radius of about 9.6 mm, and if the hollow one has the same outside, its wall is only about 0.45 mm thick, about one skin depth. Even so, a thin tube keeps the field out almost as well as a solid cylinder:

![Fraction of the field kept out by an aluminium tube vs wall thickness](figures/hollow_vs_filled.png)

That is why the mass didn't matter. The model even gives the small difference between the two pieces (37.9 against 37.5 kHz) with the right sign, though with this many approximations that may be partly luck. It does not explain the whole drop in amplitude: it predicts about 3.3 V and we measured 1.6–1.9 V.

The other samples raised the frequency by 2.6–3.8%, which corresponds to blocking only 5–7% of the coil: they were simply much smaller. In the case of the gold pen, the gold is probably only a thin layer over another metal; that layer is much thinner than the skin depth, so the coil mostly sees the metal underneath. The silver chain is the exception: it *lowered* the frequency, something eddy currents can't do, since they always reduce the inductance. A small steel part, such as the spring in the clasp, would explain it, but I can't check that now.

### A loose end in the oscillator

With the nominal components, the circuit should oscillate at about 15 kHz, but every figure of the report shows 31.6 kHz. The coil must have been about 0.66 mH rather than the 2.9 mH marked on it, or the capacitors smaller than their nominal values. The model uses 0.66 mH, calibrated with the empty coil; it only needs that value to be right for the relative changes.

The revised report, in [English](report/report_en.pdf) and [Spanish](report/informe.pdf), includes this analysis. The [original 2025 report](report/original_2025/informe_original_2025.pdf) is kept as it was submitted.

## Limitations

- There are no raw data; everything comes from curves digitized from the report figures.
- The sizes of the copper and brass cylinders, the gold pen and the silver chain were not recorded, so the model can only say what fraction of the coil each one blocked.
- The wall of the hollow aluminium piece is inferred from its mass, assuming the same outside radius as the filled one.
- The model treats the samples as long cylinders in a uniform field and does not include the saturation of the op-amp, which probably explains why it underestimates the drop in amplitude.

## References

1. Y. Kraftmakher, *Metal detection and the Theremin in the classroom*, Bar-Ilan University (2004).
2. L. D. Landau and E. M. Lifshitz, *Electrodynamics of Continuous Media*, 2nd ed., Pergamon (1984), chapter on eddy currents.
3. Texas Instruments, *TL08x JFET-Input Operational Amplifiers*, datasheet.

---

Santino Viviani · [LinkedIn](https://www.linkedin.com/in/santino-viviani-33233a379/)

Code under the MIT license; text, figures and data under CC BY 4.0.
