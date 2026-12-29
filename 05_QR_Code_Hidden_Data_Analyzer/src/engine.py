from pathlib import Path
from src.qrread import decode

def run(args, practice=False):
    folder = Path(__file__).resolve().parents[1] / ("assets" if practice else "test_data")
    for name in args or [(folder / "guide.png"), (folder / "review.png")]:
        for payload in decode(name):
            text = "".join(chr(b) if 32 <= b < 127 else "." for b in payload)
            kind = "URL" if text.lower().startswith(("http://", "https://")) else "other"
            print(Path(name).name, kind, len(payload), text[:100])
