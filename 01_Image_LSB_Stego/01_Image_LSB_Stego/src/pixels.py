"""Bounded RGB PNG input and length-prefixed, one-bit LSB framing."""
import io
import struct
from pathlib import Path
from PIL import Image


def load_png(path):
    with Image.open(path) as img:
        if (img.format != "PNG" or img.mode not in ("RGB", "RGBA") or
                img.width*img.height > 4_000_000 or getattr(img, "n_frames", 1) != 1):
            raise ValueError("Use a static RGB PNG up to 4 MP")
        return img.size, bytearray(img.convert("RGB").tobytes())


def png(size, pixels):
    out = io.BytesIO()
    Image.frombytes("RGB", size, bytes(pixels)).save(out, format="PNG")
    return out.getvalue()


def basic_hide(carrier, message):
    data = struct.pack(">I", len(message)) + message
    if not message or len(data)*8 > len(carrier):
        raise ValueError("Supply a nonempty message that fits")
    for i, byte in enumerate(data):
        for j in range(8):
            pos = i*8 + j
            carrier[pos] = (carrier[pos] & 254) | ((byte >> (7-j)) & 1)


def basic_read(carrier):
    def read(start, size):
        if start + size*8 > len(carrier):
            raise ValueError("Invalid payload length")
        return bytes(sum((carrier[i+j] & 1) << (7-j) for j in range(8))
                     for i in range(start, start+size*8, 8))
    length = int.from_bytes(read(0, 4), "big")
    if length == 0:
        raise ValueError("Empty payload")
    return read(32, length)
