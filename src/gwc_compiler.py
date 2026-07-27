"""General-purpose multicarrier (OFDM-style) phase-amplitude compiler.

This module implements a real, working multicarrier modulation scheme:
raw bytes are mapped onto a bank of orthogonal subcarriers as square-QAM
phase-amplitude symbols, then combined in the time domain via an inverse
FFT (standard OFDM synthesis). Decoding reverses the process with a
forward FFT and nearest-symbol demapping.

Scope note: this is transport-medium-agnostic signal processing. It makes
no claim about *what* carries the resulting waveform (RF, acoustic,
liquid water, or otherwise) — that is a separate physical question. The
capacity figure this module reports comes from the Shannon-Hartley
theorem, driven by whatever bandwidth and SNR you supply for your actual
channel; it is not a fixed constant. Any hypothesis about signaling
through a specific medium (e.g. liquid water) is documented separately in
docs/THEORY.md as an open, unproven conjecture — this code does not
assume or prove it.
"""

from __future__ import annotations

import numpy as np


class GWCCompiler:
    """Encodes/decodes byte arrays as multicarrier phase-amplitude waveforms.

    Parameters
    ----------
    num_subcarriers : int
        Number of orthogonal frequency-domain subcarriers per OFDM symbol.
    symbol_bits : int
        Bits encoded per subcarrier per OFDM symbol (must be even, since
        bits split evenly between the in-phase and quadrature axes of a
        square QAM constellation). E.g. symbol_bits=8 gives 256-QAM.
    sample_rate : float
        Sample rate (Hz) used for capacity estimates and to give the
        waveform physical units; the IFFT/FFT math itself is rate-agnostic.
    """

    _HEADER_BYTES = 4  # big-endian byte-length prefix, for exact round-trip

    def __init__(self, num_subcarriers: int, symbol_bits: int, sample_rate: float):
        if num_subcarriers < 1:
            raise ValueError("num_subcarriers must be >= 1")
        if symbol_bits < 2 or symbol_bits % 2 != 0:
            raise ValueError("symbol_bits must be an even number >= 2")
        if sample_rate <= 0:
            raise ValueError("sample_rate must be positive")

        self.num_subcarriers = num_subcarriers
        self.symbol_bits = symbol_bits
        self.sample_rate = sample_rate

        self._bits_per_axis = symbol_bits // 2
        self._levels = 1 << self._bits_per_axis  # 2 ** bits_per_axis
        # Normalize so the average symbol energy is 1.0.
        max_level = 2 * self._levels - 1
        mean_square = np.mean(np.arange(1, max_level + 1, 2) ** 2)
        self._norm = np.sqrt(2 * mean_square)

    # -- public API ---------------------------------------------------

    def encode(self, byte_array: np.ndarray) -> np.ndarray:
        """Map a byte array to a complex baseband multicarrier waveform."""
        data = np.frombuffer(bytes(byte_array), dtype=np.uint8)
        length_header = np.array(
            [(data.size >> 24) & 0xFF, (data.size >> 16) & 0xFF,
             (data.size >> 8) & 0xFF, data.size & 0xFF],
            dtype=np.uint8,
        )
        framed = np.concatenate([length_header, data])

        bits = np.unpackbits(framed)
        bits = self._pad_bits(bits)

        symbols = self._bits_to_symbols(bits)
        symbols = self._pad_symbols(symbols)

        blocks = symbols.reshape(-1, self.num_subcarriers)
        waveform_blocks = np.fft.ifft(blocks, axis=1) * self.num_subcarriers
        return waveform_blocks.reshape(-1)

    def decode(self, waveform: np.ndarray) -> np.ndarray:
        """Recover the original byte array from an encoded waveform."""
        blocks = waveform.reshape(-1, self.num_subcarriers)
        symbols = np.fft.fft(blocks, axis=1) / self.num_subcarriers
        symbols = symbols.reshape(-1)

        bits = self._symbols_to_bits(symbols)

        header_bits = bits[: self._HEADER_BYTES * 8]
        header_bytes = np.packbits(header_bits)
        length = int(
            (int(header_bytes[0]) << 24)
            | (int(header_bytes[1]) << 16)
            | (int(header_bytes[2]) << 8)
            | int(header_bytes[3])
        )

        payload_bits = bits[self._HEADER_BYTES * 8: self._HEADER_BYTES * 8 + length * 8]
        return np.packbits(payload_bits)

    def theoretical_capacity_bits(self, snr_db: float, bandwidth_hz: float | None = None) -> float:
        """Shannon-Hartley channel capacity (bits/second) for a given SNR.

        This replaces any claimed fixed capacity figure with the actual
        physics: capacity depends on the bandwidth and signal-to-noise
        ratio of the real channel you measure, not on the modulation
        scheme alone. Supply bandwidth_hz for your actual channel; it
        defaults to this compiler's sample_rate as a nominal baseband
        bandwidth if omitted.
        """
        bandwidth = self.sample_rate if bandwidth_hz is None else bandwidth_hz
        snr_linear = 10 ** (snr_db / 10.0)
        return bandwidth * np.log2(1.0 + snr_linear)

    # -- internals ------------------------------------------------------

    def _pad_bits(self, bits: np.ndarray) -> np.ndarray:
        remainder = bits.size % self.symbol_bits
        if remainder:
            bits = np.concatenate([bits, np.zeros(self.symbol_bits - remainder, dtype=np.uint8)])
        return bits

    def _pad_symbols(self, symbols: np.ndarray) -> np.ndarray:
        remainder = symbols.size % self.num_subcarriers
        if remainder:
            pad = self.num_subcarriers - remainder
            symbols = np.concatenate([symbols, np.zeros(pad, dtype=complex)])
        return symbols

    def _bits_to_symbols(self, bits: np.ndarray) -> np.ndarray:
        chunks = bits.reshape(-1, self.symbol_bits)
        i_bits, q_bits = chunks[:, : self._bits_per_axis], chunks[:, self._bits_per_axis:]
        i_vals = self._bits_to_int(i_bits)
        q_vals = self._bits_to_int(q_bits)
        i_amp = (2 * i_vals - (self._levels - 1)) / self._norm
        q_amp = (2 * q_vals - (self._levels - 1)) / self._norm
        return i_amp + 1j * q_amp

    def _symbols_to_bits(self, symbols: np.ndarray) -> np.ndarray:
        i_vals = np.clip(
            np.round((symbols.real * self._norm + (self._levels - 1)) / 2), 0, self._levels - 1
        ).astype(np.int64)
        q_vals = np.clip(
            np.round((symbols.imag * self._norm + (self._levels - 1)) / 2), 0, self._levels - 1
        ).astype(np.int64)
        i_bits = self._int_to_bits(i_vals, self._bits_per_axis)
        q_bits = self._int_to_bits(q_vals, self._bits_per_axis)
        return np.concatenate([i_bits, q_bits], axis=1).reshape(-1)

    @staticmethod
    def _bits_to_int(bit_matrix: np.ndarray) -> np.ndarray:
        weights = 1 << np.arange(bit_matrix.shape[1] - 1, -1, -1)
        return bit_matrix @ weights

    @staticmethod
    def _int_to_bits(values: np.ndarray, width: int) -> np.ndarray:
        shifts = np.arange(width - 1, -1, -1)
        return ((values[:, None] >> shifts) & 1).astype(np.uint8)


if __name__ == "__main__":
    compiler = GWCCompiler(num_subcarriers=64, symbol_bits=8, sample_rate=1_000_000)

    message = b"TPQ-Fluida demo payload: real OFDM math, no invented physics."
    waveform = compiler.encode(np.frombuffer(message, dtype=np.uint8))
    recovered = compiler.decode(waveform)

    print(f"Original bytes:  {message}")
    print(f"Recovered bytes: {bytes(recovered)}")
    print(f"Round-trip match: {bytes(recovered) == message}")

    for snr in (0, 10, 20, 30):
        capacity = compiler.theoretical_capacity_bits(snr_db=snr)
        print(f"Shannon-Hartley capacity at {snr} dB SNR: {capacity:,.0f} bits/s")
