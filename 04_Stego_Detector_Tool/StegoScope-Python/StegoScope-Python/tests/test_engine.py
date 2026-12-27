import base64
import csv
import io
import json
import struct
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, PngImagePlugin

from stegoscope import analyze_image, analyze_batch
from stegoscope.payload import classify, entropy
from stegoscope.pixel import scan_pixels
from stegoscope.container import inspect_container
from stegoscope.report import report_json, report_csv

SAMPLES=Path(__file__).resolve().parents[1]/"samples"


def pixels(message: bytes, channels=(0,1,2), plane=0, order="big", framed=True):
    data=struct.pack(">I",len(message))+message if framed else message
    bits=np.unpackbits(np.frombuffer(data,dtype=np.uint8),bitorder=order)
    n=(len(bits)+len(channels)-1)//len(channels)+100
    rgba=np.full((n,4),128,dtype=np.uint8)
    rgba[:,3]=255
    for i,bit in enumerate(bits):
        pos,ch=divmod(i,len(channels))
        c=channels[ch]
        rgba[pos,c]=(int(rgba[pos,c])&~(1<<plane))|(int(bit)<<plane)
    return rgba


class EngineTests(unittest.TestCase):
    def test_demo_batch(self):
        expected={"clean.png":"No supported payload found","hidden-text.png":"Payload candidate found",
                  "encoded-text.png":"Payload candidate found","metadata.png":"Metadata text found",
                  "trailer.png":"Payload candidate found"}
        reports=analyze_batch((p.name,p.read_bytes()) for p in sorted(SAMPLES.glob("*.png")))
        self.assertEqual({r["filename"]:r["status"] for r in reports},expected)
        encoded=next(r for r in reports if r["filename"]=="encoded-text.png")
        self.assertEqual(encoded["candidates"][0]["decoded_text"],"Encoding is not encryption.")
        hidden=next(r for r in reports if r["filename"]=="hidden-text.png")
        self.assertEqual(hidden["candidates"][0]["text"],"StegoScope demo: this text was hidden in image pixels.")
    def test_unicode(self):
        message="Sample forensic message: नमस्ते".encode()
        r=scan_pixels(pixels(message))
        self.assertTrue(any(c.get("text")==message.decode() for c in r["candidates"]))
    def test_extended(self):
        message=b"Testing extended plane order."
        rgba=pixels(message,channels=(2,1,0),plane=1,order="little")
        self.assertFalse(any(c.get("text")==message.decode() for c in scan_pixels(rgba)["candidates"]))
        self.assertTrue(any(c.get("text")==message.decode() for c in scan_pixels(rgba,True)["candidates"]))
    def test_marker(self):
        r=scan_pixels(pixels(b"Marker terminated sample message.<END>",framed=False))
        self.assertTrue(any(c.get("text")=="Marker terminated sample message." for c in r["candidates"]))
    def test_nul(self):
        r=scan_pixels(pixels(b"This is a readable sample message.\0",framed=False))
        self.assertTrue(any(c.get("confidence")=="Medium" for c in r["candidates"]))
    def test_encoding(self):
        self.assertEqual(classify(base64.b64encode(b"Hello, world!"))["decoded_text"],"Hello, world!")
        self.assertEqual(classify(b"48656c6c6f2c20776f726c6421")["decoded_text"],"Hello, world!")
        self.assertEqual(classify(b"Hello%20world%21")["decoded_text"],"Hello world!")
    def test_binary(self):
        self.assertEqual(entropy(bytes(range(256))),8)
        self.assertEqual(classify(bytes(range(256)))["kind"],"High-entropy binary")
        self.assertEqual(classify(b"Salted__"+b"\xff"*40)["kind"],"OpenSSL salted envelope")
    def test_metadata(self):
        img=Image.new("RGB",(100,100))
        info=PngImagePlugin.PngInfo()
        info.add_text("Comment","Compressed metadata text",zip=True)
        b=io.BytesIO();img.save(b,format="PNG",pnginfo=info)
        r=inspect_container(b.getvalue())
        self.assertEqual(r["metadata"][0]["text"],"Compressed metadata text")
        self.assertFalse(r["candidates"])
    def test_iTXt_compressed(self):
        img=Image.new("RGB",(10,10))
        info=PngImagePlugin.PngInfo()
        info.add_itxt("Comment","International text नमस्ते",zip=True)
        b=io.BytesIO();img.save(b,format="PNG",pnginfo=info)
        self.assertEqual(inspect_container(b.getvalue())["metadata"][0]["text"],"International text नमस्ते")
    def test_jpeg_container_only(self):
        b=io.BytesIO();Image.new("RGB",(25,25)).save(b,format="JPEG")
        r=analyze_image(b.getvalue(),"image.jpg")
        self.assertEqual(r["status"],"Limited inspection")
        self.assertIsNone(r["signal"])
    def test_invalid_input(self):
        self.assertEqual(analyze_image(b"unrecognized")["status"],"Error")
    def test_reports(self):
        r=analyze_image((SAMPLES/"hidden-text.png").read_bytes(),"=SUM(1,2).png")
        j=json.loads(report_json([r]))
        self.assertEqual(j["images"][0]["filename"],"=SUM(1,2).png")
        rows=list(csv.reader(io.StringIO(report_csv([r]))))
        self.assertTrue(rows[1][0].startswith("'="))
        self.assertIn("StegoScope demo:",rows[1][6])
    def test_bmp(self):
        rgba=pixels(b"Hidden BMP test message.")
        n=len(rgba)
        im=Image.fromarray(rgba.reshape(1,n,4)[:,:,:3],"RGB")
        b=io.BytesIO();im.save(b,format="BMP")
        r=analyze_image(b.getvalue(),"test.bmp")
        self.assertTrue(any(c.get("text")=="Hidden BMP test message." for c in r["candidates"]))

if __name__=="__main__":
    unittest.main()
