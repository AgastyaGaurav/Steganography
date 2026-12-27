"""Conservative text and encoding classification; no cryptographic guesses."""
from __future__ import annotations

import base64
import json
import math
import re
import unicodedata
from collections import Counter
from urllib.parse import unquote_to_bytes


def entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return -sum((v/n)*math.log2(v/n) for v in counts.values())


def utf8(data: bytes) -> str | None:
    try:
        return data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None


def readable(text: str | None, minimum: int = 6) -> bool:
    if not text or len(text.strip()) < minimum:
        return False
    acceptable = sum(
        unicodedata.category(c)[0] in "LMNPSZ" or c in "\r\n\t"
        for c in text
    )
    alnum = sum(c.isalnum() for c in text)
    if any(unicodedata.category(c) == "Cc" and c not in "\r\n\t" for c in text):
        return False
    return acceptable/len(text) >= .98 and alnum/len(text) >= .35


def plausible_text(text: str | None, framed: bool = True) -> bool:
    if not readable(text):
        return False
    if framed:
        return True
    x = text.strip()
    words = re.findall(r"[^\W\d_]{3,}", x, flags=re.UNICODE)
    return len(x) >= 14 and (
        (len(words) >= 3 and any(c.isspace() for c in x)) or
        bool(re.fullmatch(r"(?:[0-9A-Fa-f]{2}){12,}", x)) or
        (len(x) % 4 == 0 and bool(re.fullmatch(r"[A-Za-z0-9+/_-]{20,}={0,2}", x)))
    )


def decode_b64(text: str) -> bytes | None:
    try:
        normalized = text.replace("-", "+").replace("_", "/")
        if len(normalized) % 4 == 1:
            return None
        return base64.b64decode(normalized + "="*((-len(normalized)) % 4), validate=True)
    except (ValueError, TypeError):
        return None


def _binary(data: bytes) -> dict:
    value = entropy(data)
    signatures = (
        (b"Salted__", "OpenSSL salted envelope", "Envelope marker recognized; cipher and key are not known from this alone."),
        (b"\x1f\x8b\x08", "GZIP container", "Compression signature, not encryption."),
        (b"PK\x03\x04", "ZIP container", "Archive signature; entries may be compressed or encrypted."),
        (b"\x89PNG\r\n\x1a\n", "PNG data", "Embedded image signature, not text encryption."),
    )
    for magic, kind, note in signatures:
        if data.startswith(magic):
            return {"kind": kind, "note": note, "entropy": value}
    if len(data) >= 128 and value >= 6.5:
        return {"kind": "High-entropy binary", "note": "May be compressed, encrypted or random. No cipher can be identified reliably.", "entropy": value}
    return {"kind": "Unidentified binary", "note": "No supported text or recognized container signature.", "entropy": value}


def classify(data: bytes) -> dict:
    """Return format hypotheses, original text, optional decoded text and entropy."""
    text = utf8(data)
    if not readable(text):
        return {**_binary(data), "hex_preview": data[:48].hex(" ")}
    x = text.strip()
    h = entropy(data)
    result = {"kind": "Plain or unidentified text", "note": "Readable text; no recognized encoding or encryption envelope. Printable ciphertext is possible.", "entropy": h, "text": text}
    def make(kind: str, note: str, **extra):
        return {**result, "kind": kind, "note": note, **extra}
    if x.startswith("-----BEGIN PGP MESSAGE-----"):
        return make("OpenPGP armored message", "PGP envelope recognized; decryption requires the relevant key or passphrase.")
    if x.startswith(("-----BEGIN ENCRYPTED PRIVATE KEY-----", "-----BEGIN PGP PRIVATE KEY BLOCK-----")):
        return make("Armored key material", "Recognizable sensitive key container; no decryption attempted.")
    parts = x.split(".")
    if len(parts) in (3, 5) and all(re.fullmatch(r"[A-Za-z0-9_-]+", p) or (len(parts)==5 and i==1 and not p) for i,p in enumerate(parts)):
        try:
            header = json.loads(decode_b64(parts[0]) or b"{}")
            if isinstance(header, dict) and isinstance(header.get("alg"), str):
                return make(
                    "Possible JWE" if len(parts)==5 else "Possible JWT/JWS",
                    "Encryption envelope; key needed, header not verified." if len(parts)==5 else "Token-like structure; usually signed, not necessarily encrypted. Signature not verified.",
                    decoded_text=json.dumps(header, ensure_ascii=False, indent=2),
                )
        except (ValueError, UnicodeError, TypeError):
            pass
    if re.search(r"%[0-9A-Fa-f]{2}", x):
        decoded = utf8(unquote_to_bytes(x))
        if decoded != x and readable(decoded):
            return make("URL/percent encoding", "Reversible encoding, not encryption.", decoded_text=decoded)
    if len(x) >= 12 and re.fullmatch(r"(?:[0-9A-Fa-f]{2})+", x):
        raw = bytes.fromhex(x)
        d = utf8(raw)
        if readable(d):
            return make("Hex encoding", "Reversible encoding, not encryption.", decoded_text=d)
        nested = _binary(raw)
        return make("Possible hex-encoded " + nested["kind"], "Hex is an encoding. "+nested["note"], decoded_hex=raw[:48].hex(" "))
    if len(x) >= 12 and re.fullmatch(r"[A-Za-z0-9+/_-]+={0,2}", x) and (len(x)%4 == 0 or "-" in x or "_" in x):
        raw = decode_b64(x)
        if raw:
            d = utf8(raw)
            if readable(d):
                return make("Base64 encoding", "Reversible encoding, not encryption.", decoded_text=d)
            nested = _binary(raw)
            if re.search(r"[=+/_-]", x) or nested["kind"] not in ("Unidentified binary","High-entropy binary"):
                return make("Possible Base64-encoded "+nested["kind"], "Base64 is an encoding. "+nested["note"], decoded_hex=raw[:48].hex(" "))
    return result
