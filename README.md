# TPQ-Fluida

An exploratory project asking: can a liquid water medium carry multiple
simultaneous phase-amplitude signaling channels, the way RF OFDM multiplexes
data across many subcarriers?

That question is **open and untested**. This repo is built so the parts that
are real (working code, standard information theory) are clearly separated
from the part that's a hypothesis (whether water actually behaves this way).

## What's real

- **`src/gwc_compiler.py`** — a working, tested multicarrier (OFDM-style)
  modulator/demodulator. It maps byte arrays onto a configurable bank of
  subcarriers as square-QAM phase-amplitude symbols and synthesizes a
  waveform via IFFT (and reverses the process on decode). Round-trips
  arbitrary byte data exactly; see `tests/test_gwc_compiler.py`.
- **Capacity math** — `theoretical_capacity_bits()` computes the real
  Shannon-Hartley bound (`C = B·log2(1+SNR)`) for whatever bandwidth and SNR
  you give it. It does not assume or output a fixed number like "999 bytes
  per cycle" — capacity depends on your actual channel, which you have to
  measure.

## What's conjecture

Whether liquid water can actually serve as the transmission medium for this
kind of multicarrier signaling at a useful data rate — and, if so, over what
frequency range and with how much crosstalk — is **not established**. See
[`docs/THEORY.md`](docs/THEORY.md) for:

- The real physics this idea has to be consistent with (liquid water's
  actual picosecond-scale vibrational relaxation times, what near-zero-index
  metamaterials actually do), including where an earlier draft of this
  project's numbers didn't match measured physics.
- The hypothesis stated plainly, broken into checkable premises.

## How to actually test it

[`docs/EXPERIMENT.md`](docs/EXPERIMENT.md) describes a small, safe bench
experiment — off-the-shelf ultrasonic transducers, a water tank, and this
repo's compiler — to measure real attenuation, SNR, and crosstalk instead of
assuming them. It includes explicit pass/fail criteria: what result would
support the hypothesis, and what would falsify it.

## Quick start

```bash
pip install numpy pytest
python3 src/gwc_compiler.py        # round-trip demo + capacity examples
python3 -m pytest tests/ -v        # test suite
```

```python
from src.gwc_compiler import GWCCompiler
import numpy as np

compiler = GWCCompiler(num_subcarriers=64, symbol_bits=8, sample_rate=1_000_000)
waveform = compiler.encode(np.frombuffer(b"hello", dtype=np.uint8))
recovered = compiler.decode(waveform)
assert bytes(recovered) == b"hello"

# Real capacity bound for a channel you've actually measured:
compiler.theoretical_capacity_bits(snr_db=20, bandwidth_hz=1_000_000)
```

## Repo layout

```
src/gwc_compiler.py      Multicarrier phase-amplitude compiler (NumPy)
tests/test_gwc_compiler.py   Round-trip and capacity tests
docs/THEORY.md            Established physics vs. open hypothesis
docs/EXPERIMENT.md        Safe, falsifiable bench test plan
```
