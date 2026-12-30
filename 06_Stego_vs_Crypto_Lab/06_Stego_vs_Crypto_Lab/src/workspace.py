"""Translate validated dashboard requests to this project's local CLI."""
import base64
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
NAME = 'Channel'
COMMAND = [sys.executable, str(ROOT / "main.py")]
MAX_BYTES = 15 * 1024 * 1024


def prepare():
    """Check the local build before accepting any requests."""
    return None


def call(args, settings=None):
    env = os.environ.copy()
    for key in ("TRAIL_COVER", "TRAIL_POLICY", "TRAIL_BUDGET", "TRAIL_PASSPHRASE"):
        env.pop(key, None)
    env.update(settings or {})
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        result = subprocess.run([*COMMAND, *map(str, args)], env=env, cwd=ROOT,
                                capture_output=True, timeout=25, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("The run took too long. Use a smaller input.") from exc
    if result.returncode:
        error = result.stderr.decode("utf-8", errors="replace").strip().splitlines()
        detail = error[-1][:250] if error else "Cannot process this input. Check its format."
        raise ValueError(detail)
    if len(result.stdout) > 2_000_000:
        raise ValueError("Report too large. Use a smaller sample.")
    return result.stdout.decode("utf-8", errors="replace").rstrip("\n")


def field(request, key, default=""):
    value = request.get(key, default)
    if not isinstance(value, str) or "\0" in value:
        raise ValueError("Expected text for " + key)
    return value


def files(request, work, suffix, count=1):
    items = request.get("files", [])
    if not isinstance(items, list) or len(items) > count:
        raise ValueError(f"Choose up to {count} file(s).")
    total = 0
    paths = []
    for i, item in enumerate(items, 1):
        if not isinstance(item, str):
            raise ValueError("Invalid file.")
        data = base64.b64decode(item, validate=True)
        total += len(data)
        if total > MAX_BYTES:
            raise ValueError("Maximum total upload is 15 MiB.")
        dest = work / f"input-{i}{suffix}"
        dest.write_bytes(data)
        paths.append(dest)
    return paths



def execute(request):
    """Run in a new directory. The browser cannot select system paths or flags."""
    dataset = field(request, "dataset", "example")
    if dataset not in ("example", "practice"):
        raise ValueError("Choose example or practice.")
    folder = ROOT / ("test_data" if dataset == "example" else "assets")
    with TemporaryDirectory(prefix="studio-") as tmp:
        work = Path(tmp)
        inputs = files(request, work, ".bin")
        source = inputs[0] if inputs else folder / "sample.txt"
        if "text" in request and not inputs:
            source = work / "text.txt"
            source.write_bytes(field(request, "text").encode())
        args = [source]
        return {"report": call(args, {"TRAIL_COVER": str(folder / "cover.png")}), "bytes": source.stat().st_size}
