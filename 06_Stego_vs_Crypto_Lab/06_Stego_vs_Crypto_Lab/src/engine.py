from pathlib import Path
import os
from src.secure import seal
from src.pixels import load_png, basic_hide, basic_read, png

def read_file(name):
    with Path(name).open("rb") as stream:
        data = stream.read(16 * 1024 * 1024 + 1)
    if len(data) > 16 * 1024 * 1024:
        raise ValueError("Input exceeds 16 MiB")
    return data


def run(args, practice=False):
    folder = Path(__file__).resolve().parents[1] / ("assets" if practice else "test_data")
    if len(args) > 1:
        raise ValueError("Use a short text file")
    data = read_file(args[0] if args else (folder / "sample.txt"))
    _, pixels = load_png(os.getenv("TRAIL_COVER", folder / "cover.png"))
    before = bytes(pixels)
    basic_hide(pixels, data)
    sealed = seal(data, os.urandom(32))
    print("message bytes", len(data))
    print("sealed bytes", len(sealed))
    print("LSB slots", (len(data)+4)*8)
    print("changed channels", sum(a != b for a, b in zip(before, pixels)))
