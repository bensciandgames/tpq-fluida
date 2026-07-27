# TPQ-Fluida: Falsifiable Bench Experiment

Goal: get real measurements on whether a water medium can carry multiple
simultaneous phase-amplitude channels with usable SNR, instead of asserting
it. This is a small, safe, hobby-bench-sized test — not the "self-accelerating
thermal feedback loop" apparatus in the original pitch, which describes an
uncontrolled runaway thermal process and should not be built.

## What this tests

Premises 1 and 2 from `THEORY.md`: whether water, over a safe/achievable
frequency band, supports multiple low-crosstalk signaling channels, and
what SNR (and therefore what Shannon-Hartley capacity) you actually get.

This experiment uses **ultrasound**, not RF, because it's the achievable
option on a hobby bench: safe, low-power ultrasonic transducers and DAQ
hardware are cheap and commonly available, whereas transmitting meaningful
RF power through water without an RF engineering background and shielded
lab space is neither safe nor practical to prescribe here.

## Equipment

- 2+ off-the-shelf piezo ultrasonic transducers, matched pair, operating in
  the range of ~40 kHz–1 MHz (standard low-power ranging/cleaning-type
  transducers — check the datasheet's rated drive voltage and stay within it).
- Small water tank (a few liters is enough — e.g. an aquarium or plastic bin).
- Signal generator or a DAC (e.g. USB audio interface / low-cost DAQ) capable
  of outputting the multicarrier waveform from `src/gwc_compiler.py`.
- Receiver: matched transducer + ADC/oscilloscope capable of sampling at
  least 2x your highest subcarrier frequency (Nyquist).
- A basic multimeter to confirm you're staying within the transducer's rated
  voltage/power — do not exceed datasheet limits.

## Safety notes

- Stay within the transducer manufacturer's rated drive voltage/power at all
  times. This is a low-power signal-integrity test, not a power-transfer
  experiment — there is no reason to drive anything near its limits.
- No sealed heating elements, no runaway/self-reinforcing feedback loops of
  any kind. If any component gets warm during a short test run, stop and
  investigate before continuing.
- Standard electrical-near-water precautions: battery/low-voltage DAQ
  equipment only near the tank; keep mains-powered equipment (amplifiers,
  the computer itself) physically separated from the water and any spills.
- Keep run times short (seconds, not sustained hours) while characterizing
  the setup.

## Protocol

1. **Baseline channel characterization.** With a single subcarrier at a time
   (`num_subcarriers=1` equivalent, or just a plain sine sweep), transmit
   through the water path and record received amplitude/phase across your
   target frequency range. This gives you water's actual transfer function
   (attenuation vs. frequency) for your path length — the real premise-1 data
   point that the original 1 GHz/1 THz numbers skipped.

2. **Multicarrier transmission.** Use `GWCCompiler` to encode a known test
   payload (e.g. a repeating known byte pattern) at a modest subcarrier count
   (start with `num_subcarriers=4` or `8`, `symbol_bits=2` or `4` — don't
   start at 256-QAM) within the frequency band characterized in step 1.
   Transmit through the water tank and capture the received waveform.

3. **Decode and measure.** Run the received waveform through `decode()`.
   Record:
   - Bit error rate (fraction of bits that don't match the known payload).
   - Measured SNR per subcarrier (signal power vs. noise-floor power at each
     subcarrier frequency, from the captured spectrum).
   - Measured inter-channel crosstalk (energy leaking into adjacent
     subcarrier bins that shouldn't be there).

4. **Compare to the Shannon-Hartley prediction.** Feed your measured
   bandwidth and SNR into `theoretical_capacity_bits()`. Compare the
   predicted capacity to what you actually achieved (accounting for the bit
   error rate). If measured performance is far below the prediction, that
   tells you where the real bottleneck is (attenuation, crosstalk, transducer
   bandwidth, etc.) rather than leaving it unexplained.

5. **Scale up incrementally, only if step 2–4 succeed.** Increase
   `num_subcarriers` and/or `symbol_bits` in small steps, re-measuring bit
   error rate and SNR at each step, to find where the real system's limits
   are — rather than assuming a fixed 999-channel/256-state figure up front.

## Pass / fail criteria

- **Supports the hypothesis:** bit-error-free (or low, correctable-BER)
  recovery of a multicarrier payload through the water path, with measured
  SNR reasonably consistent with the Shannon-Hartley prediction, at a
  subcarrier count greater than 1 (i.e. genuine multi-channel behavior, not
  just single-channel transmission that happens to work).
- **Falsifies (or narrows) the hypothesis:** bit errors that don't improve
  with lower subcarrier counts/simpler constellations, or measured SNR/
  crosstalk that makes multi-channel operation impractical at any tested
  frequency band — in which case, record the measured attenuation and
  crosstalk data; that's a real result even if it's negative, and it tells
  you which premise in `THEORY.md` actually broke.

Record raw measurements (attenuation vs. frequency, BER, SNR) regardless of
outcome — a negative result with real numbers is more useful than an
unfalsified claim.
