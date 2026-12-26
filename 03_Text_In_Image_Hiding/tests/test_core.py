"""Run with python -m unittest discover -s tests -v."""
import io
import unittest

import numpy as np
from PIL import Image

from stegano import (
    SteganographyError, capacity_bytes, decode_image, encode_image,
    inspect_image, load_image, save_png,
)

PASSWORD = "long-demo-passphrase!"
MESSAGE = "Hello PixelVault! नमस्ते 🔐\nSecond line."


def carrier(width=160, height=120):
    rng = np.random.default_rng(42)
    return Image.fromarray(rng.integers(0, 256, (height, width, 3), dtype=np.uint8))


class PixelVaultTest(unittest.TestCase):
    def test_all_modes_png_roundtrip(self):
        for mode in (1, 2, 3):
            with self.subTest(mode=mode):
                image = carrier()
                result = encode_image(image, MESSAGE, mode, PASSWORD)
                exported = save_png(result)
                recovered = load_image(exported, decode=True)
                self.assertEqual(inspect_image(recovered).mode, mode)
                self.assertEqual(decode_image(recovered, PASSWORD), MESSAGE)
                diff = np.abs(np.array(result, dtype=np.int16) - np.array(image, dtype=np.int16))
                self.assertLessEqual(diff.max(), 3 if mode == 2 else 1)

    def test_capacity_exact_and_oversize(self):
        image = carrier(20, 20)
        cap = capacity_bytes(image, 1)
        self.assertGreater(capacity_bytes(image, 2), cap)
        self.assertLess(capacity_bytes(image, 3), cap)
        self.assertEqual(decode_image(encode_image(image, "a" * cap)), "a" * cap)
        with self.assertRaisesRegex(SteganographyError, "capacity"):
            encode_image(image, "a" * (cap + 1))

    def test_utf8_capacity(self):
        image = carrier(10, 6)
        self.assertEqual(capacity_bytes(image, 1), 6)
        with self.assertRaisesRegex(SteganographyError, "capacity"):
            encode_image(image, "🔐🔐")

    def test_wrong_password_and_random_ciphertext(self):
        image = carrier()
        first = encode_image(image, MESSAGE, 3, PASSWORD)
        second = encode_image(image, MESSAGE, 3, PASSWORD)
        self.assertNotEqual(save_png(first), save_png(second))
        with self.assertRaisesRegex(SteganographyError, "Wrong passphrase"):
            decode_image(first, "wrong-password")
        with self.assertRaisesRegex(SteganographyError, "Enter the original"):
            decode_image(first)
        with self.assertRaisesRegex(SteganographyError, "at least 12"):
            encode_image(image, MESSAGE, 3, "short")

    def test_corruption_rejected(self):
        encoded = encode_image(carrier(), MESSAGE)
        channels = np.array(encoded).reshape(-1)
        channels[128] ^= 1
        corrupted = Image.fromarray(channels.reshape(encoded.height, encoded.width, 3))
        with self.assertRaisesRegex(SteganographyError, "integrity check"):
            decode_image(corrupted)

    def test_unencoded_image_rejected(self):
        with self.assertRaisesRegex(SteganographyError, "No PixelVault"):
            inspect_image(carrier())

    def test_empty_text_small_image_and_unknown_method(self):
        with self.assertRaisesRegex(SteganographyError, "Enter text"):
            encode_image(carrier(), "")
        with self.assertRaisesRegex(SteganographyError, "capacity"):
            encode_image(carrier(2, 2), "a")
        with self.assertRaisesRegex(SteganographyError, "Unsupported"):
            encode_image(carrier(), "a", 4)

    def test_transparent_carrier_is_flattened(self):
        image = Image.new("RGBA", (20, 20), (255, 0, 0, 0))
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        loaded = load_image(buf.getvalue())
        self.assertEqual(loaded.mode, "RGB")
        self.assertEqual(loaded.getpixel((0, 0)), (255, 255, 255))
        self.assertEqual(decode_image(encode_image(loaded, "hello")), "hello")

    def test_invalid_image_and_jpeg_decoder(self):
        with self.assertRaises(SteganographyError):
            load_image(b"not an image")
        buf = io.BytesIO()
        carrier().save(buf, format="JPEG")
        self.assertEqual(load_image(buf.getvalue()).format, None)
        with self.assertRaisesRegex(SteganographyError, "requires an original PNG"):
            load_image(buf.getvalue(), decode=True)


if __name__ == "__main__":
    unittest.main()
