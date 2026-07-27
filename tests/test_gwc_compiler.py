import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from gwc_compiler import GWCCompiler  # noqa: E402


@pytest.fixture(params=[
    dict(num_subcarriers=16, symbol_bits=2, sample_rate=48_000),
    dict(num_subcarriers=64, symbol_bits=8, sample_rate=1_000_000),
    dict(num_subcarriers=8, symbol_bits=4, sample_rate=44_100),
])
def compiler(request):
    return GWCCompiler(**request.param)


@pytest.mark.parametrize("payload", [
    b"",
    b"a",
    b"hello, world",
    bytes(range(256)),
    os.urandom(500),
])
def test_round_trip_exact(compiler, payload):
    waveform = compiler.encode(np.frombuffer(payload, dtype=np.uint8))
    recovered = compiler.decode(waveform)
    assert bytes(recovered) == payload


def test_invalid_symbol_bits_rejected():
    with pytest.raises(ValueError):
        GWCCompiler(num_subcarriers=16, symbol_bits=3, sample_rate=48_000)
    with pytest.raises(ValueError):
        GWCCompiler(num_subcarriers=16, symbol_bits=0, sample_rate=48_000)


def test_invalid_num_subcarriers_rejected():
    with pytest.raises(ValueError):
        GWCCompiler(num_subcarriers=0, symbol_bits=4, sample_rate=48_000)


def test_invalid_sample_rate_rejected():
    with pytest.raises(ValueError):
        GWCCompiler(num_subcarriers=16, symbol_bits=4, sample_rate=0)


@pytest.mark.parametrize("bandwidth,snr_db", [
    (1_000_000, 0),
    (1_000_000, 10),
    (48_000, 20),
    (2_000_000, 30),
])
def test_capacity_matches_shannon_hartley(bandwidth, snr_db):
    compiler = GWCCompiler(num_subcarriers=64, symbol_bits=8, sample_rate=bandwidth)
    expected = bandwidth * math.log2(1.0 + 10 ** (snr_db / 10.0))
    assert compiler.theoretical_capacity_bits(snr_db, bandwidth_hz=bandwidth) == pytest.approx(expected)


def test_capacity_defaults_bandwidth_to_sample_rate():
    compiler = GWCCompiler(num_subcarriers=32, symbol_bits=4, sample_rate=500_000)
    expected = compiler.theoretical_capacity_bits(15, bandwidth_hz=500_000)
    actual = compiler.theoretical_capacity_bits(15)
    assert actual == pytest.approx(expected)


def test_capacity_increases_with_snr():
    compiler = GWCCompiler(num_subcarriers=32, symbol_bits=4, sample_rate=500_000)
    low = compiler.theoretical_capacity_bits(0)
    high = compiler.theoretical_capacity_bits(30)
    assert high > low
