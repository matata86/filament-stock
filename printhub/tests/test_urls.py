import unittest

from app.makerworld.urls import (find_makerworld_url, host_allowed, instance_compat, is_p2s_instance, is_p2s_other,
                                 parse_link, pick_p2s_instance)


class ParseLink(unittest.TestCase):
    def test_variants(self):
        cases = {
            "https://makerworld.com/en/models/123-nazev#profileId-456": (123, 456),
            "https://makerworld.com/cs/models/123-nazev-modelu#profileId-456": (123, 456),
            "https://makerworld.com/models/123": (123, None),
            "https://makerworld.com/en/models/987654-some-title?from=search": (987654, None),
            "https://makerworld.com/en/models/55?from=recommend#profileId-77": (55, 77),
            "https://www.makerworld.com/zh/models/9-x?profileId=12": (9, 12),
            "  https://makerworld.com/en/models/5-a  ": (5, None),
        }
        for url, expected in cases.items():
            self.assertEqual(parse_link(url), expected, url)

    def test_rejects(self):
        for url in ("https://example.com/en/models/1", "https://makerworld.com.evil.com/models/1",
                    "https://makerworld.com/en/users/5", "ftp://makerworld.com/models/1", "nonsense", ""):
            with self.assertRaises(ValueError, msg=url):
                parse_link(url)

    def test_find_in_share_text(self):
        text = "Skvělý model! https://makerworld.com/en/models/123-abc#profileId-9 díky."
        self.assertEqual(find_makerworld_url(None, text), "https://makerworld.com/en/models/123-abc#profileId-9")
        self.assertEqual(find_makerworld_url("https://makerworld.com/models/7).", "x"), "https://makerworld.com/models/7")
        self.assertIsNone(find_makerworld_url("https://example.com/models/1", "bez odkazu", None))
        self.assertIsNone(find_makerworld_url("https://makerworld.com/en/", ""))


class Instances(unittest.TestCase):
    def test_object_compat(self):
        design = {"instances": [
            {"id": 1, "title": "A1", "extention": {"modelInfo": {"compatibility": {"devModelName": "N2S", "devProductName": "A1"}}}},
            {"id": 2, "title": "P2S", "extention": {"modelInfo": {"compatibility": {"devModelName": "N7", "devProductName": "P2S"}}}},
        ]}
        self.assertEqual(pick_p2s_instance(design)["id"], 2)

    def test_list_of_strings(self):
        design = {"instances": [
            {"id": 1, "title": "x", "compatibility": ["A1"]},
            {"id": 2, "title": "y", "compatibility": ["A1", "N7"]},
        ]}
        self.assertEqual(pick_p2s_instance(design)["id"], 2)

    def test_list_of_objects_and_other(self):
        design = {"instances": [{"id": 3, "title": "z", "extention": {"modelInfo": {
            "compatibility": [{"devModelName": "BL-P001", "devProductName": "X1 Carbon"}],
            "otherCompatibility": [{"devModelName": "N7", "devProductName": "P2S"}]}}}]}
        self.assertEqual(pick_p2s_instance(design)["id"], 3)

    def test_title_and_design_level(self):
        self.assertTrue(is_p2s_instance({"id": 1, "title": "Benchy (P2S)"}, {}))
        design = {"extention": {"modelInfo": {"compatibility": {"devModelName": "N7"}}}, "instances": [{"id": 4, "title": "t"}]}
        self.assertEqual(pick_p2s_instance(design)["id"], 4)
        self.assertEqual(instance_compat({"id": 4}, design)[0]["devModelName"], "N7")

    def test_primary_preferred_over_other(self):
        design = {"instances": [
            {"id": 1, "title": "x", "extention": {"modelInfo": {
                "compatibility": [{"devModelName": "BL-P001", "devProductName": "X1 Carbon"}],
                "otherCompatibility": [{"devModelName": "N7", "devProductName": "P2S"}]}}},
            {"id": 2, "title": "y", "extention": {"modelInfo": {"compatibility": [{"devModelName": "N7"}]}}},
        ]}
        self.assertEqual(pick_p2s_instance(design)["id"], 2)
        self.assertFalse(is_p2s_instance(design["instances"][0], design))
        self.assertTrue(is_p2s_other(design["instances"][0], design))

    def test_fallback_to_first_instance(self):
        design = {"instances": [{"id": 1, "title": "t", "compatibility": ["A1"]},
                                {"id": 2, "title": "u", "compatibility": ["X1"]}]}
        self.assertEqual(pick_p2s_instance(design)["id"], 1)
        self.assertIsNone(pick_p2s_instance({}))

    def test_other_before_first(self):
        design = {"instances": [
            {"id": 1, "title": "t", "compatibility": ["A1"]},
            {"id": 2, "title": "u", "extention": {"modelInfo": {"compatibility": [{"devModelName": "X1"}],
                                                                  "otherCompatibility": [{"devModelName": "N7"}]}}}]}
        self.assertEqual(pick_p2s_instance(design)["id"], 2)


class Whitelist(unittest.TestCase):
    def test_allowed(self):
        for u in ("https://makerworld.bblmw.com/a/b.png?sig=1", "https://public-cdn.bblmw.com/x.jpg",
                  "https://bblmw.com/x", "https://bucket.s3.us-west-2.amazonaws.com/f.3mf?X-Amz-Signature=abc"):
            self.assertTrue(host_allowed(u), u)

    def test_denied(self):
        for u in ("https://sqs.us-east-1.amazonaws.com/x", "https://evil.execute-api.amazonaws.com/x",
                  "https://s3.evil.com/a", "http://makerworld.bblmw.com/a", "https://evil.com/a", "https://bblmw.com.evil.com/a",
                  "https://makerworld.bblmw.com@evil.com/a", "https://evil.com/.bblmw.com",
                  "https://makerworld.bblmw.com:8443/a", "https://user:pw@makerworld.bblmw.com/a",
                  "https://notbblmw.com/a", "https://evilamazonaws.com/a", "file:///etc/passwd", "", "//x"):
            self.assertFalse(host_allowed(u), u)


if __name__ == "__main__":
    unittest.main()
