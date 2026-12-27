"""Offline analysis pipeline. All outputs are JSON serializable."""
from __future__ import annotations
import hashlib
import io
from pathlib import Path
import warnings
import numpy as np
from PIL import Image
from .container import detect_format, inspect_container
from .pixel import scan_pixels, STRENGTH

MAX_FILES=100
MAX_FILE_BYTES=40*1024*1024
MAX_PIXELS=20_000_000


def summarize(candidates, metadata, stats, inspection_complete=True):
    if any(c["confidence"]=="High" for c in candidates):
        return "Payload candidate found",90,"Supported framing or readable appended content."
    if any(c["confidence"]=="Medium" for c in candidates):
        return "Review suggested",60,"Possible unframed or appended payload."
    if candidates:
        return "Review suggested",35,"Low-confidence binary candidate; may be coincidental."
    if metadata:
        return "Metadata text found",20,"Text in standard image metadata; not proof of steganography."
    if stats and stats["samples"]>=10000 and stats["pair_groups"]>=50 and abs(stats["ones_ratio"]-.5)<.005 and stats["pair_chi_per_group"] is not None and stats["pair_chi_per_group"]<1.4:
        return "Review suggested",25,"LSB balance and pair counts resemble random noise; not proof of hidden content."
    if not inspection_complete:
        return "Limited inspection",None,"Only supported container evidence was checked; pixel steganography was not assessed."
    return "No supported payload found",0,"No matching text or binary framing found by the tested methods."


def analyze_image(data: bytes, filename="image", deep=False) -> dict:
    fmt=detect_format(data)
    result={"filename":str(filename),"file_bytes":len(data),"format":fmt,
            "sha256":hashlib.sha256(data).hexdigest(),"dimensions":None,
            "scan_mode":"Extended" if deep else "Standard","candidates":[],"metadata":[],"warnings":[],"stats":None}
    if not data or len(data)>MAX_FILE_BYTES or fmt=="Unknown":
        reason="Empty file." if not data else "File exceeds 40 MiB." if len(data)>MAX_FILE_BYTES else "Unrecognized image signature."
        return {**result,"status":"Error","signal":None,"reason":reason}
    result.update(inspect_container(data,fmt))
    complete=False
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error",Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as image:
                width,height=image.size
                result["dimensions"]=[width,height]
                if width*height>MAX_PIXELS:
                    raise ValueError("Image exceeds 20 megapixels; pixel analysis skipped.")
                if fmt in ("PNG","BMP"):
                    rgba=np.asarray(image.convert("RGBA"))
                    pixel=scan_pixels(rgba,deep)
                    result["candidates"]=pixel["candidates"]+result["candidates"]
                    result["stats"]=pixel["stats"]
                    complete=True
                else:
                    result["warnings"].append(f"{fmt} pixel extraction is unsupported; only container inspection performed.")
    except (OSError,ValueError,Image.DecompressionBombError,Image.DecompressionBombWarning) as exc:
        result["warnings"].append(f"Pixel inspection unavailable: {exc}")
    result["candidates"].sort(key=lambda x: STRENGTH[x["confidence"]],reverse=True)
    status,signal,reason=summarize(result["candidates"],result["metadata"],result["stats"],complete)
    result.update(status=status,signal=signal,reason=reason,pixel_inspection_complete=complete)
    return result


def analyze_batch(files, deep=False):
    """Analyze iterable of (filename, bytes) pairs; maximum 100 files."""
    results=[]
    for i,(name,data) in enumerate(files):
        if i>=MAX_FILES: break
        results.append(analyze_image(data,name,deep))
    return results


def analyze_path(path: str | Path, deep=False) -> dict:
    path=Path(path)
    if path.stat().st_size>MAX_FILE_BYTES:
        return {"filename":path.name,"status":"Error","reason":"File exceeds 40 MiB.","signal":None,"candidates":[],"metadata":[],"warnings":[]}
    return analyze_image(path.read_bytes(),path.name,deep)
