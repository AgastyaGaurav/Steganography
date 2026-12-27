"""Read bounded PNG text, JPEG comments and supported file trailers."""
from __future__ import annotations
import zlib
from .payload import classify, readable, utf8
from .pixel import MAX_PAYLOAD, candidate

MAX_METADATA = 512 * 1024
MAX_ENTRIES = 40


def detect_format(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"): return "PNG"
    if data.startswith(b"\xff\xd8\xff"): return "JPEG"
    if data.startswith(b"BM"): return "BMP"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP": return "WebP"
    if data.startswith((b"GIF87a",b"GIF89a")): return "GIF"
    return "Unknown"


def inflate(data: bytes) -> bytes:
    obj = zlib.decompressobj()
    out = obj.decompress(data, MAX_METADATA+1)
    if len(out)>MAX_METADATA or obj.unconsumed_tail or not obj.eof:
        raise ValueError("Compressed metadata exceeds limit or is incomplete.")
    return out


def inspect_container(data: bytes, fmt: str | None = None) -> dict:
    fmt = fmt or detect_format(data)
    metadata, candidates, warnings = [], [], []
    end = None
    def add_meta(key, source, text):
        if len(metadata)>=MAX_ENTRIES:
            if "Metadata entry limit reached." not in warnings:
                warnings.append("Metadata entry limit reached.")
            return
        if text.strip():
            payload = classify(text.encode("utf-8"))
            metadata.append({"key": key, "source": source, "text": text, "classification": payload["kind"], "decoded_text": payload.get("decoded_text"), "note":payload["note"]})
    if fmt == "PNG":
        pos = 8
        while pos+12 <= len(data):
            length = int.from_bytes(data[pos:pos+4],"big")
            kind = data[pos+4:pos+8]
            start, stop = pos+8, pos+8+length
            if stop+4 > len(data):
                warnings.append("Malformed or truncated PNG chunk.")
                break
            if kind == b"IEND":
                end = stop+4
                break
            if kind in (b"tEXt",b"zTXt",b"iTXt"):
                try:
                    if length>MAX_METADATA:
                        raise ValueError("Metadata field exceeds inspection limit.")
                    raw = data[start:stop]
                    key, rest = raw.split(b"\0",1)
                    if not (1 <= len(key) <= 79):
                        raise ValueError("Invalid PNG text keyword.")
                    name = key.decode("latin-1")
                    if kind == b"tEXt":
                        value = rest.decode("latin-1")
                    elif kind == b"zTXt":
                        if rest[:1]!=b"\0": raise ValueError("Unknown PNG compression method.")
                        value = inflate(rest[1:]).decode("latin-1")
                    else:
                        if len(rest)<2 or rest[0] not in (0,1) or rest[1]!=0:
                            raise ValueError("Invalid iTXt compression fields.")
                        _,_,value_bytes=rest[2:].split(b"\0",2)
                        value=(inflate(value_bytes) if rest[0] else value_bytes).decode("utf-8")
                    add_meta(name,"PNG "+kind.decode(),value)
                except (ValueError, UnicodeError, zlib.error) as exc:
                    warnings.append(f"PNG metadata: {exc}")
            pos=stop+4
        if end is None: warnings.append("PNG end marker not found.")
    elif fmt == "JPEG":
        pos=2
        while pos+3<len(data) and data[pos]==255:
            while pos<len(data) and data[pos]==255: pos+=1
            if pos>=len(data): break
            marker=data[pos];pos+=1
            if marker in (0xda,0xd9): break
            if marker in (0xd8,1) or 0xd0<=marker<=0xd7: continue
            if pos+2>len(data): break
            length=int.from_bytes(data[pos:pos+2],"big")
            if length<2 or pos+length>len(data): break
            if marker==0xfe:
                raw=data[pos+2:pos+length]
                add_meta("Comment","JPEG COM",utf8(raw) or raw.decode("latin-1"))
            pos+=length
        marker=data.rfind(b"\xff\xd9")
        if marker>=2: end=marker+2
        else: warnings.append("JPEG end marker not found.")
    elif fmt == "BMP" and len(data)>=6:
        length=int.from_bytes(data[2:6],"little")
        if 54<=length<=len(data): end=length
    elif fmt == "WebP" and len(data)>=12:
        length=int.from_bytes(data[4:8],"little")+8
        if 12<=length<=len(data): end=length
    if end is not None and end<len(data):
        extra=data[end:end+MAX_PAYLOAD]
        if readable(utf8(extra)):
            candidates.append(candidate(extra,"File trailer","Bytes after declared end","High","Readable data appended after the normal image end; may be legitimate."))
        elif any(extra):
            candidates.append(candidate(extra,"File trailer","Bytes after declared end","Medium","Nonzero appended bytes; may be legitimate."))
        warnings.append(f"{len(data)-end} trailing byte(s) after declared image end.")
    return {"metadata":metadata,"candidates":candidates,"warnings":warnings}
