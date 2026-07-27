# TPQ-Fluida: Theory — Established Physics vs. Open Hypothesis

This document exists to keep two things separate that are easy to blur together
when you're excited about an idea: what is actually known and measured, and
what is a conjecture you haven't tested yet. Both are useful. Confusing one for
the other is how you end up building hardware on a false premise.

## Part 1 — Established physics

These are real, citable numbers and relationships. Nothing here is specific to
TPQ-Fluida; they are general physics and information theory that any design in
this space has to be consistent with.

### 1.1 Vibrational (phonon) relaxation times in liquid water

Liquid water's vibrational and orientational relaxation processes are
**picosecond-scale**, not nanosecond-scale:

- O–H stretch vibrational relaxation (T1): roughly 200 fs – 1 ps, commonly
  cited around 260 fs for the dilute HOD-in-D2O system and similar orders of
  magnitude for neat water, measured by ultrafast IR pump-probe spectroscopy.
- Librational (hindered rotation) and hydrogen-bond network rearrangement
  dynamics: roughly 0.1–2 ps.
- Orientational relaxation of the water dipole (dielectric relaxation): ~8–10
  ps at room temperature (the "Debye relaxation" time seen in water's
  microwave dielectric spectrum).

None of these are anywhere near 1 nanosecond (1,000–10,000x longer than the
longest of the numbers above). A derivation that starts from "water has a
1 ns phonon coherence lifetime" is starting from a number that doesn't match
measured values by three to four orders of magnitude, and any channel-spacing
or bandwidth figure built on top of it inherits that error.

### 1.2 Shannon-Hartley channel capacity

For *any* real communication channel — RF, acoustic, optical, or otherwise —
the maximum error-free data rate is bounded by the Shannon-Hartley theorem:

```
C = B * log2(1 + SNR)
```

where `C` is capacity in bits/second, `B` is bandwidth in Hz, and `SNR` is the
linear signal-to-noise ratio. Capacity is **not a fixed number of bytes per
cycle** — it depends entirely on the bandwidth and SNR your actual physical
channel delivers. `src/gwc_compiler.py`'s `theoretical_capacity_bits()`
implements this directly: give it a real bandwidth and a real measured SNR
(e.g. from the experiment in `EXPERIMENT.md`), and it returns the honest
capacity bound for that channel — not a number derived from an assumed
constant.

This also means "999 orthogonal 1 GHz-spaced channels across 1 THz" isn't
meaningful on its own. Spacing that many channels that tightly only works if
the medium actually has enough coherence bandwidth to support non-overlapping,
low-crosstalk subcarriers at that spacing — which is an empirical question
about the medium, not something you get for free from a bandwidth ratio.

### 1.3 Near-zero-index and topological metamaterials

Real near-zero-index (NZI) and topological metamaterials can do some
genuinely useful things: NZI media can support strong field enhancement and
directive/impedance-matched propagation because the effective wavelength
inside them becomes very large; topological photonic/phononic structures can
provide backscatter-protected edge or waveguide modes for certain
frequency ranges. Both are real, published research areas.

What they do **not** do is generically "suppress backscattering noise" for
an arbitrary signal in an arbitrary medium at arbitrary SNR. The noise
suppression and protection those structures provide is specific to the
mode, frequency band, and geometry engineered for — it's not a general
knob you can turn to make a noisy channel resolve more amplitude/phase
states. Any claim that a specific NZI/topological wall design gets you to a
specific SNR (e.g., enough to resolve 256 states) needs to cite the
structure's actual measured or simulated transmission/backscatter spectrum,
not just gesture at the category of material.

## Part 2 — Open hypothesis (explicitly unproven)

This is the actual TPQ-Fluida idea, stated as a hypothesis rather than a
result:

> **Hypothesis:** A liquid water medium can support multiple simultaneous,
> distinguishable phase-amplitude signaling channels — analogous to RF
> OFDM — carrying practically useful data rates over short distances.

This is a legitimate thing to be curious about and worth testing. It is
**not** currently demonstrated, and the original derivation that motivated
the "999 Bytes per cycle" figure is not a valid path to it, for the reasons
in Part 1. To be a coherent, testable hypothesis, it needs to be broken into
premises that can each be checked:

1. **Premise: water supports multiple orthogonal signaling channels over the
   frequency range you intend to use.** This depends on water's actual
   acoustic/EM transfer function (attenuation vs. frequency, dispersion,
   scattering) over that range — not on phonon coherence time. This is
   directly measurable (see `EXPERIMENT.md`).
2. **Premise: crosstalk between adjacent channels is low enough to resolve
   the intended constellation size (e.g. 256-QAM).** This is an SNR question,
   answerable by measuring the actual noise floor and inter-channel leakage
   in a real setup, then checking it against the Shannon-Hartley bound for
   your target bit rate.
3. **Premise: the medium's attenuation over the relevant path length doesn't
   dominate before you get useful SNR.** Water is significantly more
   absorptive than air or vacuum for both RF (due to conductivity/dielectric
   loss) and ultrasound (due to viscosity), especially at higher frequencies
   — this needs to be measured for your specific frequency band and path
   length, not assumed away.

Until these are checked, "TPQ-Fluida" should be described as *an untested
multicarrier-signaling-through-water hypothesis*, not as a specified,
working system with a fixed capacity number. `EXPERIMENT.md` describes a
small, safe bench setup to start checking premise 1 and 2 directly.
