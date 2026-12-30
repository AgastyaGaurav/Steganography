"""Small-file AES-256-GCM format shared with the C++ examples."""
import hashlib
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag


def derive(phrase, salt):
    return hashlib.pbkdf2_hmac("sha256", phrase, salt, 600_000, 32)


def secret():
    phrase = os.environ.get("TRAIL_PASSPHRASE", "").encode("utf-8")
    if len(phrase) < 12:
        raise ValueError("Set TRAIL_PASSPHRASE to at least 12 bytes")
    return phrase


def seal(data, phrase):
    salt, nonce = os.urandom(16), os.urandom(12)
    return salt + nonce + AESGCM(derive(phrase, salt)).encrypt(nonce, data, None)


def unseal(envelope, phrase):
    if len(envelope) < 44:
        raise ValueError("Truncated envelope")
    key = derive(phrase, envelope[:16])
    try:
        return AESGCM(key).decrypt(envelope[16:28], envelope[28:], None)
    except InvalidTag as error:
        raise ValueError("Authentication failed") from error
