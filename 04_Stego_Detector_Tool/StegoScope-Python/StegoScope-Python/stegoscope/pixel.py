"""Bounded contiguous bit-plane extraction and descriptive LSB statistics."""
from __future__ import annotations
import numpy as np
from .payload import classify, plausible_text, utf8

MAX_PAYLOAD = 128 * 1024
STRENGTH = {"High": 3, "Medium": 2, "Low": 1}


def candidate(data: bytes, source: str, framing: str, confidence: str, rationale: str) -> dict:
    return {"source": source, "framing": framing, "confidence": confidence,
            "byte_count": len(data), "rationale": rationale, **classify(data)}


def extract_stream(rgba: np.ndarray, channels=(0, 1, 2), plane=0, bit_order="big") -> bytes:
    pixels = rgba.reshape(-1, 4)
    max_bits = (MAX_PAYLOAD+16)*8
    stop = min(len(pixels), (max_bits+len(channels)-1)//len(channels))
    bits = ((pixels[:stop, list(channels)].reshape(-1) >> plane) & 1)[:max_bits]
    bits = bits[:len(bits)//8*8]
    return np.packbits(bits, bitorder=bit_order).tobytes()


def probe_stream(stream: bytes, source: str) -> list[dict]:
    results = []
    def add_text(data, framing, confidence, reason, framed=True):
        if plausible_text(utf8(data), framed):
            results.append(candidate(data, source, framing, confidence, reason))
    if len(stream) >= 10:
        for order in ("big", "little"):
            length = int.from_bytes(stream[:4], order)
            for label, n in (("byte length", length),("bit length", length//8 if length%8 == 0 else 0)):
                if not (6 <= n <= min(MAX_PAYLOAD, len(stream)-4)):
                    continue
                raw = stream[4:4+n]
                frame = f"32-bit {order}-endian {label}"
                if plausible_text(utf8(raw)):
                    results.append(candidate(raw, source, frame, "High", "Plausible length header followed by readable UTF-8."))
                elif label == "byte length" and n >= 16:
                    c = classify(raw)
                    if c["kind"] in ("OpenSSL salted envelope","ZIP container","GZIP container","PNG data"):
                        results.append(candidate(raw, source, frame, "High", "Plausible length and identifiable binary signature."))
                    elif n >= 128 and c["kind"] == "High-entropy binary":
                        results.append(candidate(raw, source, frame, "Low", "Plausible length with high entropy; may be coincidental."))
    stop = stream.find(b"\x00")
    if stop >= 14:
        add_text(stream[:stop], "NUL terminator", "Medium", "Readable start-of-stream followed by NUL; may be incidental.", False)
    for marker in (b"\xff\xfe", b"<END>", b"#####", b"===END===", b"END_OF_MESSAGE"):
        stop = stream.find(marker, 6)
        if stop >= 6:
            label = "FF FE" if marker == b"\xff\xfe" else marker.decode()
            add_text(stream[:stop], "End marker " + label, "High", "Recognizable end marker after readable UTF-8.")
    return results


def pixel_statistics(rgba: np.ndarray) -> dict:
    pixels = rgba.reshape(-1,4)
    step = max(1, (len(pixels)+249_999)//250_000)
    values = pixels[::step,:3].reshape(-1)
    if not len(values):
        return {"samples":0, "ones_ratio":None, "transition_ratio":None, "pair_chi_per_group":None, "pair_groups":0}
    bits = values & 1
    counts = np.bincount(values, minlength=256).astype(float)
    a,b = counts[::2],counts[1::2]
    totals = a+b
    mask = totals>=10
    groups = int(mask.sum())
    chi = float(np.sum((a[mask]-b[mask])**2/totals[mask])/groups) if groups else None
    return {"samples":int(len(values)), "ones_ratio":float(bits.mean()),
            "transition_ratio":float((bits[1:]!=bits[:-1]).mean()) if len(bits)>1 else None,
            "pair_chi_per_group":chi, "pair_groups":groups}


def scan_pixels(rgba: np.ndarray, deep=False) -> dict:
    channels = [("RGB",(0,1,2)),("R",(0,)),("G",(1,)),("B",(2,))]
    if deep:
        channels += [("BGR",(2,1,0)),("RGBA",(0,1,2,3)),("A",(3,))]
    findings = []
    for name, indexes in channels:
        for plane in ((0,1) if deep else (0,)):
            for order in (("big","little") if deep else ("big",)):
                s = extract_stream(rgba, indexes, plane, order)
                source = f"Pixel {name} · plane {plane} · {'MSB' if order=='big' else 'LSB'}-first"
                findings.extend(probe_stream(s, source))
    dedup = {}
    for item in findings:
        key = item.get("text") or item.get("hex_preview") or item["kind"]
        old = dedup.get(key)
        if old is None or STRENGTH[item["confidence"]] > STRENGTH[old["confidence"]]:
            dedup[key] = item
    ordered = sorted(dedup.values(), key=lambda x: STRENGTH[x["confidence"]], reverse=True)
    return {"candidates": ordered[:25], "stats": pixel_statistics(rgba)}
