"""Testy kontraktowe miniprojektu LSB-1 vs LSB-2.

Uruchomienie (z katalogu mini-projekt): python -m unittest discover -s tests -v
"""
import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.framing import pack_frame, read_frame, to_bits  # noqa: E402
from src.lsb import capacity_bits, embed_lsb_k, extract_lsb_k, extractor  # noqa: E402
from src.metrics import ber, max_abs_diff, mse_psnr  # noqa: E402

RNG = np.random.default_rng(2026)


def random_cover(shape=(32, 48)):
    return RNG.integers(0, 256, size=shape, dtype=np.uint8)


def random_bits(n):
    return RNG.integers(0, 2, size=n, dtype=np.uint8)


class RoundTrip(unittest.TestCase):
    def test_roundtrip_ber_zero(self):
        for k in (1, 2):
            for shape in [(32, 48), (16, 16, 3)]:
                cover = random_cover(shape)
                for n in (0, 1, 7, 333, capacity_bits(shape, k)):
                    with self.subTest(k=k, shape=shape, n=n):
                        bits = random_bits(n)
                        stego = embed_lsb_k(cover, bits, k)
                        out = extract_lsb_k(stego, n, k)
                        self.assertEqual(out.dtype, np.uint8)
                        self.assertEqual(out.size, n)
                        if n:
                            self.assertEqual(ber(bits, out), 0.0)

    def test_odd_bit_count_k2(self):
        cover = random_cover()
        bits = random_bits(101)
        out = extract_lsb_k(embed_lsb_k(cover, bits, 2), 101, 2)
        np.testing.assert_array_equal(out, bits)

    def test_known_values(self):
        cover = np.array([[0b10101010, 0b11111111]], dtype=np.uint8)
        stego = embed_lsb_k(cover, np.array([0, 1, 1, 0], dtype=np.uint8), 2)
        np.testing.assert_array_equal(stego, [[0b10101001, 0b11111110]])


class Safety(unittest.TestCase):
    def test_input_not_modified(self):
        for k in (1, 2):
            cover = random_cover()
            before = cover.copy()
            embed_lsb_k(cover, random_bits(500), k)
            np.testing.assert_array_equal(cover, before)

    def test_max_abs_diff_bound(self):
        for k in (1, 2):
            cover = random_cover((64, 64))
            stego = embed_lsb_k(cover, random_bits(capacity_bits(cover.shape, k)), k)
            self.assertLessEqual(max_abs_diff(cover, stego), 2 ** k - 1)
            # tylko k najmlodszych bitow moze sie zmienic
            mask = np.uint8(0xFF ^ (2 ** k - 1))
            np.testing.assert_array_equal(cover & mask, stego & mask)

    def test_capacity_boundary(self):
        for k in (1, 2):
            cover = random_cover((8, 8))
            cap = capacity_bits(cover.shape, k)
            self.assertEqual(cap, 64 * k)
            embed_lsb_k(cover, random_bits(cap), k)
            with self.assertRaises(ValueError):
                embed_lsb_k(cover, random_bits(cap + 1), k)
            with self.assertRaises(ValueError):
                extract_lsb_k(cover, cap + 1, k)

    def test_invalid_inputs(self):
        cover = random_cover()
        with self.assertRaises(ValueError):
            embed_lsb_k(cover, np.array([0, 2]), 1)
        with self.assertRaises(ValueError):
            embed_lsb_k(cover, random_bits(4), 3)
        with self.assertRaises(TypeError):
            embed_lsb_k(cover.astype(np.int16), random_bits(4), 1)
        with self.assertRaises(ValueError):
            extract_lsb_k(cover, -1, 2)


class Framing(unittest.TestCase):
    def test_frame_roundtrip_and_tamper(self):
        message = "Tajna wiadomość: ąężśćź".encode("utf-8")
        frame_bits = to_bits(pack_frame(message))
        for k in (1, 2):
            cover = random_cover((64, 64))
            stego = embed_lsb_k(cover, frame_bits, k)
            cap = capacity_bits(cover.shape, k)
            self.assertEqual(read_frame(stego, extractor(k), cap), message)

            # odwrocenie 1 bitu ladunku (za 8-bajtowym naglowkiem) -> blad HMAC
            tampered_bits = frame_bits.copy()
            tampered_bits[64 + 3] ^= 1
            tampered = embed_lsb_k(cover, tampered_bits, k)
            with self.assertRaisesRegex(ValueError, "Authentication failed"):
                read_frame(tampered, extractor(k), cap)


class Metrics(unittest.TestCase):
    def test_psnr_inf(self):
        a = random_cover()
        mse, psnr = mse_psnr(a, a.copy())
        self.assertEqual(mse, 0.0)
        self.assertEqual(psnr, float("inf"))

    def test_ber_length_mismatch(self):
        with self.assertRaises(ValueError):
            ber(np.zeros(3), np.zeros(4))


class RegressionLab1(unittest.TestCase):
    def test_k1_matches_lab1(self):
        path = ROOT.parent / "lab1" / "lab1.py"
        if not path.exists():
            self.skipTest("lab1/lab1.py not found")
        spec = importlib.util.spec_from_file_location("lab1_ref", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cover = random_cover((40, 40))
        bits = random_bits(1234)
        np.testing.assert_array_equal(mod.embed_lsb(cover, bits), embed_lsb_k(cover, bits, 1))
        np.testing.assert_array_equal(mod.extract_lsb(cover, 1234), extract_lsb_k(cover, 1234, 1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
