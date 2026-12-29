"""Decode QR symbols locally using the ZBar C API and Pillow."""
from ctypes import CDLL, c_int, c_uint, c_ulong, c_void_p, c_char_p, string_at
from ctypes.util import find_library
from PIL import Image


def decode(path):
    with Image.open(path) as image:
        if image.format != "PNG" or image.width * image.height > 4_000_000:
            raise ValueError("Use a PNG up to 4 MP")
        width, height = image.size
        pixels = image.convert("L").tobytes()
    library = find_library("zbar")
    if not library:
        raise ValueError("Install the ZBar runtime")
    api = CDLL(library)
    ptr = c_void_p

    def bind(name, result, *args):
        fn = getattr(api, "zbar_" + name)
        fn.restype = result
        fn.argtypes = list(args)
        return fn

    scanner = bind("image_scanner_create", ptr)()
    frame = bind("image_create", ptr)()
    try:
        if not scanner or not frame:
            raise ValueError("ZBar allocation failed")
        config = bind("image_scanner_set_config", c_int, ptr, c_int, c_int, c_int)
        if config(scanner, 0, 0, 0) or config(scanner, 64, 0, 1):
            raise ValueError("QR decoder unavailable")
        bind("image_set_format", None, ptr, c_ulong)(frame, int.from_bytes(b"Y800", "little"))
        bind("image_set_size", None, ptr, c_uint, c_uint)(frame, width, height)
        bind("image_set_data", None, ptr, c_char_p, c_ulong, ptr)(frame, pixels, len(pixels), None)
        if bind("scan_image", c_int, ptr, ptr)(scanner, frame) < 1:
            raise ValueError("No readable QR symbol")
        symbol = bind("image_first_symbol", ptr, ptr)(frame)
        results = []
        while symbol:
            address = bind("symbol_get_data", ptr, ptr)(symbol)
            size = bind("symbol_get_data_length", c_uint, ptr)(symbol)
            results.append(string_at(address, size))
            symbol = bind("symbol_next", ptr, ptr)(symbol)
        return sorted(results)
    finally:
        if frame:
            bind("image_destroy", None, ptr)(frame)
        if scanner:
            bind("image_scanner_destroy", None, ptr)(scanner)
