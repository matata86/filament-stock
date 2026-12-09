import logging
import unittest

from app.logsafe import RedactFilter, mask_email, redact


class Redact(unittest.TestCase):
    def test_secrets(self):
        cases = [
            ("Authorization: Bearer abc.def-123", "abc.def-123"),
            ('{"accessToken": "eyJhbGciOi.secret"}', "eyJhbGciOi.secret"),
            ('{"code":"482913","email":"x"}', "482913"),
            ("password=hunter2&x=1", "hunter2"),
            ("login for jane.doe@example.com failed", "jane.doe"),
            ("GET https://makerworld.bblmw.com/f.3mf?at=1&sig=SECRET123", "SECRET123"),
            ("token: tok_abcdef", "tok_abcdef"),
        ]
        for text, secret in cases:
            self.assertNotIn(secret, redact(text), text)

    def test_keeps_harmless_text(self):
        self.assertEqual(redact("Slicování dokončeno za 12 s"), "Slicování dokončeno za 12 s")
        self.assertIn("https://api.bambulab.com/v1/x", redact("volám https://api.bambulab.com/v1/x?limit=1"))

    def test_mask_email(self):
        self.assertEqual(mask_email("user@example.com"), "u***@example.com")

    def test_filter(self):
        rec = logging.LogRecord("t", logging.INFO, "f", 1, "kod %s", ("code=999111",), None)
        RedactFilter().filter(rec)
        self.assertNotIn("999111", rec.getMessage())


if __name__ == "__main__":
    unittest.main()
