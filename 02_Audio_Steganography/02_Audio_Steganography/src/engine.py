from pathlib import Path
from src.pixels import basic_hide, basic_read

def read_file(name):
    with Path(name).open("rb") as stream:
        data = stream.read(16 * 1024 * 1024 + 1)
    if len(data) > 16 * 1024 * 1024:
        raise ValueError("Input exceeds 16 MiB")
    return data


def run(args, practice=False):
    folder = Path(__file__).resolve().parents[1] / ("assets" if practice else "test_data")
    if args and not (len(args) == 4 and args[0] == "hide" or len(args) == 3 and args[0] == "read"):
        raise ValueError("Use hide WAV TEXT NEW_WAV or read WAV NEW_TEXT")
    wav = bytearray(read_file(args[1] if args else (folder / "silence.wav")))
    if (len(wav) < 44 or wav[:4] != b"RIFF" or wav[8:16] != b"WAVEfmt " or
            wav[16:22] != b"\x10\x00\x00\x00\x01\x00" or wav[34:36] != b"\x10\x00" or
            wav[36:40] != b"data" or int.from_bytes(wav[40:44], "little") != len(wav)-44 or len(wav)%2):
        raise ValueError("Use a canonical 44-byte-header PCM16 WAV")
    samples = wav[44::2]
    if not args or args[0] == "hide":
        message = read_file(args[2] if args else (folder / "sample.txt"))
        basic_hide(samples, message)
        wav[44::2] = samples
        if not args:
            if basic_read(wav[44::2]) != message:
                raise ValueError("Round trip failed")
            print("PCM round trip OK", len(message), "bytes")
            return
        result = wav
    else:
        result = basic_read(samples)
    with open(args[-1], "xb") as out:
        out.write(result)
