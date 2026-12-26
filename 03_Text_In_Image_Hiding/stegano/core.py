"""PixelVault v1: text-in-image encoding, inspection and decoding.

The binary format matches the PixelVault JavaScript edition.
All image processing and cryptography are implemented in Python.
"""
from __future__ import annotations

import io
import os
import struct
import zlib
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


MAGIC = b"PVLT"
VERSION = 1
HEADER = struct.Struct(">4sBBII2s")
HEADER_CHANNELS = HEADER.size * 8
SALT_SIZE, NONCE_SIZE, TAG_SIZE = 16, 12, 16
ENCRYPTION_OVERHEAD = SALT_SIZE + NONCE_SIZE + TAG_SIZE
ITERATIONS = 600_000
MAX_PIXELS = 12_000_000
MAX_CARRIER_BYTES = 20 * 1024 * 1024
MAX_PNG_BYTES = 60 * 1024 * 1024


class SteganographyError(ValueError):
    """An invalid image, payload, method, or passphrase."""


@dataclass(frozen=True)
class Mode:
    name: str
    bits: int
    encrypted: bool
    level: str


MODES = {
    1: Mode("Basic LSB", 1, False, "Simple"),
    2: Mode("High-capacity LSB", 2, False, "Intermediate"),
    3: Mode("Encrypted LSB", 1, True, "Advanced"),
}


@dataclass(frozen=True)
class Metadata:
    mode: int
    payload_bytes: int
    checksum: int

    @property
    def method(self) -> Mode:
        return MODES[self.mode]


def _mode(mode: int) -> Mode:
    if mode not in MODES:
        raise SteganographyError("Unsupported method.")
    return MODES[mode]


def _validate_dimensions(image: Image.Image) -> None:
    if not (0 < image.width * image.height <= MAX_PIXELS):
        raise SteganographyError("Choose an image of at most 12 megapixels.")


def load_image(data: bytes, *, decode: bool = False) -> Image.Image:
    """Load a supported image without retaining metadata or file handles."""
    if len(data) > (MAX_PNG_BYTES if decode else MAX_CARRIER_BYTES):
        raise SteganographyError("Image exceeds the upload size limit.")
    try:
        with Image.open(io.BytesIO(data)) as opened:
            allowed = {"PNG"} if decode else {"PNG", "JPEG", "WEBP"}
            if opened.format not in allowed:
                raise SteganographyError(
                    "Decoder requires an original PNG." if decode
                    else "Select a PNG, JPEG or WebP carrier."
                )
            _validate_dimensions(opened)
            if getattr(opened, "n_frames", 1) > 1:
                raise SteganographyError("Animated images are not supported.")
            # Decode the actual pixels, not a thumbnail.
            if decode:
                return opened.convert("RGB")
            image = ImageOps.exif_transpose(opened).convert("RGBA")
            background = Image.new("RGBA", image.size, "white")
            return Image.alpha_composite(background, image).convert("RGB")
    except SteganographyError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise SteganographyError("Unable to read a supported image file.") from exc


def capacity_bytes(image: Image.Image, mode: int) -> int:
    """Maximum UTF-8 plaintext bytes, accounting for all overhead."""
    settings = _mode(mode)
    _validate_dimensions(image)
    available = max(0, image.width * image.height * 3 - HEADER_CHANNELS)
    return max(0, available * settings.bits // 8
               - (ENCRYPTION_OVERHEAD if settings.encrypted else 0))


def _channels(image: Image.Image) -> np.ndarray:
    _validate_dimensions(image)
    return np.array(image.convert("RGB"), dtype=np.uint8, copy=True).reshape(-1)


def _write_bytes(channels: np.ndarray, data: bytes, offset: int, bits: int) -> None:
    # Big-endian bit ordering: RGB sequence, most significant group first.
    values = np.frombuffer(data, dtype=np.uint8)
    shifts = np.arange(8 - bits, -1, -bits, dtype=np.uint8)
    mask = (1 << bits) - 1
    groups = ((values[:, None] >> shifts) & mask).reshape(-1)
    end = offset + len(groups)
    if end > channels.size:
        raise SteganographyError("Image capacity exceeded.")
    channels[offset:end] = (channels[offset:end] & (255 ^ mask)) | groups


def _read_bytes(channels: np.ndarray, length: int, offset: int, bits: int) -> bytes:
    end = offset + length * (8 // bits)
    if length < 0 or end > channels.size:
        raise SteganographyError("Payload length exceeds image capacity.")
    mask = (1 << bits) - 1
    shifts = np.arange(8 - bits, -1, -bits, dtype=np.uint8)
    groups = (channels[offset:end] & mask).reshape(-1, 8 // bits)
    return np.bitwise_or.reduce(groups << shifts, axis=1).astype(np.uint8).tobytes()


def _key(passphrase: str, salt: bytes) -> bytes:
    return PBKDF2HMAC(
        algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITERATIONS
    ).derive(passphrase.encode("utf-8"))


def _encrypt(data: bytes, passphrase: str) -> bytes:
    if len(passphrase) < 12:
        raise SteganographyError("Use a passphrase of at least 12 characters.")
    salt, nonce = os.urandom(SALT_SIZE), os.urandom(NONCE_SIZE)
    ciphertext = AESGCM(_key(passphrase, salt)).encrypt(nonce, data, None)
    return salt + nonce + ciphertext


def _decrypt(payload: bytes, passphrase: str) -> bytes:
    if not passphrase:
        raise SteganographyError("Enter the original encryption passphrase.")
    if len(payload) <= ENCRYPTION_OVERHEAD:
        raise SteganographyError("Invalid encrypted payload.")
    salt = payload[:SALT_SIZE]
    nonce = payload[SALT_SIZE:SALT_SIZE + NONCE_SIZE]
    ciphertext = payload[SALT_SIZE + NONCE_SIZE:]
    try:
        return AESGCM(_key(passphrase, salt)).decrypt(nonce, ciphertext, None)
    except InvalidTag as exc:
        raise SteganographyError("Wrong passphrase or corrupted encrypted message.") from exc


def encode_image(
    image: Image.Image, text: str, mode: int = 1, passphrase: str = ""
) -> Image.Image:
    """Create an RGB image with an embedded UTF-8 message."""
    settings = _mode(mode)
    data = text.encode("utf-8")
    if not data:
        raise SteganographyError("Enter text before encoding.")
    if len(data) > capacity_bytes(image, mode):
        raise SteganographyError("Text exceeds selected image's capacity.")
    payload = _encrypt(data, passphrase) if settings.encrypted else data
    header = HEADER.pack(
        MAGIC, VERSION, mode, len(payload), zlib.crc32(payload), b"\x00\x00"
    )
    channels = _channels(image)
    _write_bytes(channels, header, 0, 1)
    _write_bytes(channels, payload, HEADER_CHANNELS, settings.bits)
    return Image.fromarray(channels.reshape(image.height, image.width, 3))


def _inspect_channels(channels: np.ndarray) -> Metadata:
    if channels.size < HEADER_CHANNELS:
        raise SteganographyError("Image is too small for a PixelVault header.")
    raw = _read_bytes(channels, HEADER.size, 0, 1)
    magic, version, mode, length, checksum, _ = HEADER.unpack(raw)
    if magic != MAGIC:
        raise SteganographyError("No PixelVault message detected.")
    if version != VERSION:
        raise SteganographyError("Unsupported PixelVault version.")
    settings = _mode(mode)
    minimum = ENCRYPTION_OVERHEAD + 1 if settings.encrypted else 1
    if length < minimum or HEADER_CHANNELS + length * (8 // settings.bits) > channels.size:
        raise SteganographyError("Invalid payload length. The image may be damaged.")
    return Metadata(mode, length, checksum)


def inspect_image(image: Image.Image) -> Metadata:
    """Read and validate the header; this does not decrypt or verify payload."""
    return _inspect_channels(_channels(image))


def decode_image(image: Image.Image, passphrase: str = "") -> str:
    """Validate stored payload and recover text using automatic method detection."""
    channels = _channels(image)
    metadata = _inspect_channels(channels)
    payload = _read_bytes(channels, metadata.payload_bytes, HEADER_CHANNELS, metadata.method.bits)
    if zlib.crc32(payload) != metadata.checksum:
        raise SteganographyError("Payload integrity check failed. The image may have been modified.")
    data = _decrypt(payload, passphrase) if metadata.method.encrypted else payload
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SteganographyError("Recovered data is not valid UTF-8 text.") from exc


def save_png(image: Image.Image) -> bytes:
    """Export an RGB PNG without source metadata or lossy conversion."""
    output = io.BytesIO()
    # Recreate the image so inherited metadata is not saved accidentally.
    Image.fromarray(np.array(image.convert("RGB"))).save(output, format="PNG")
    return output.getvalue()
