"""Ordered (Bayer) dither at the 8-bit quantization step (#2). Flicker-free + sub-LSB by contract."""
import numpy as np
from colorkit import correct


def test_quantize8_no_dither_is_plain_round():
    a = np.array([[[0.0, 0.5, 1.0], [0.2, 0.4, 0.6]]], dtype=np.float64)
    out = correct._quantize8(a, dither=False)
    assert out.dtype == np.uint8
    assert np.array_equal(out, np.clip(np.rint(a * 255.0), 0, 255).astype(np.uint8))


def test_quantize8_dither_is_deterministic_and_sub_lsb():
    a = np.random.RandomState(0).rand(64, 64, 3)
    d1 = correct._quantize8(a, dither=True)
    d2 = correct._quantize8(a, dither=True)
    assert np.array_equal(d1, d2)  # ordered Bayer = no RNG = identical every call (flicker-free)
    plain = correct._quantize8(a, dither=False)
    assert int(np.max(np.abs(d1.astype(int) - plain.astype(int)))) <= 1  # never more than 1 LSB


def test_quantize8_clips_to_byte_range():
    a = np.array([[[-0.5, 1.5, 0.5]]], dtype=np.float64)
    out = correct._quantize8(a, dither=True)
    assert out.min() >= 0 and out.max() <= 255


def test_dither_actually_perturbs_a_flat_ramp():
    # On a flat-ish value that sits between two codes, dither must produce BOTH codes across the
    # tile (that is what breaks banding); plain rounding produces a single code.
    a = np.full((8, 8, 1), 100.4 / 255.0, dtype=np.float64)
    plain = correct._quantize8(a, dither=False)
    dithered = correct._quantize8(a, dither=True)
    assert len(np.unique(plain)) == 1
    assert len(np.unique(dithered)) >= 2
