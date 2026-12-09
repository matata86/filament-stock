import unittest

from app import thumbs
from app.makerworld import describe


class DescribeTest(unittest.TestCase):
    def test_text_and_gallery(self):
        d = {"summary": "<p>钳子 收纳 架子 很好</p><script>alert(1)</script><ul><li>a &amp; b</li></ul>"
                        "<p><img src=\"https://makerworld.bblmw.com/x.webp\"><img src=\"https://evil.com/y.png\"></p>",
             "summaryTranslated": "<p>Pliers holder</p>",
             "coverUrl": "https://makerworld.bblmw.com/c.jpg",
             "designExtension": {"design_pictures": [{"url": "https://makerworld.bblmw.com/c.jpg"},
                                                     {"url": "https://makerworld.bblmw.com/d.jpg"}]}}
        self.assertEqual(describe.description(d), (["Pliers holder"], True))
        self.assertEqual(describe.html_text(d["summary"])[0], ["钳子 收纳 架子 很好", "• a & b"])
        self.assertEqual(describe.gallery(d), ["https://makerworld.bblmw.com/c.jpg", "https://makerworld.bblmw.com/d.jpg",
                                               "https://makerworld.bblmw.com/x.webp"])
        self.assertEqual(describe.description({"summary": "<p>Hello</p>"}), (["Hello"], False))

    def test_thumb_sniff_and_size(self):
        self.assertEqual(thumbs.sniff(b"\xff\xd8\xff\xe0"), "image/jpeg")
        self.assertEqual(thumbs.sniff(b"RIFF\0\0\0\0WEBPVP8"), "image/webp")
        self.assertIsNone(thumbs.sniff(b"<svg onload"))
        self.assertTrue(thumbs.sized("https://makerworld.bblmw.com/a.jpg", "s").endswith("w_400/format,webp"))
        self.assertEqual(thumbs.sized("https://makerworld.bblmw.com/a.jpg?x=1", "l"), "https://makerworld.bblmw.com/a.jpg?x=1")
        self.assertEqual(thumbs.sized("https://s3.amazonaws.com/a.jpg", "s"), "https://s3.amazonaws.com/a.jpg")
