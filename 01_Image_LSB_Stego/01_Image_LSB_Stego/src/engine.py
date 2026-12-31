from pathlib import Path
from src.pixels import load_png, basic_hide, basic_read, png

def read_file(name):
    with Path(name).open("rb") as stream:
        data = stream.read(16 * 1024 * 1024 + 1)
    if len(data) > 16 * 1024 * 1024:
        raise ValueError("Input exceeds 16 MiB")
    return data


def run(args, practice=False):
    folder = Path(__file__).resolve().parents[1] / ("assets" if practice else "test_data")
    if not args:
        _, pixels = load_png((folder / "cover.png"))
        data = read_file((folder / "sample.txt"))
        basic_hide(pixels, data)
        if basic_read(pixels) != data:
            raise ValueError("Round trip failed")
        print("PNG message recovered", len(data), "bytes")
    elif len(args) == 4 and args[0] == "hide":
        size, pixels = load_png(args[1])
        basic_hide(pixels, read_file(args[2]))
        with open(args[3], "xb") as output:
            output.write(png(size, pixels))
    elif len(args) == 3 and args[0] == "read":
        _, pixels = load_png(args[1])
        data = basic_read(pixels)
        with open(args[2], "xb") as output:
            output.write(data)
    else:
        raise ValueError("Use hide IMAGE TEXT NEW_PNG or read PNG NEW_TEXT")
