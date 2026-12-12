import unittest
from pathlib import Path
from unittest.mock import patch
from document_notes import sections, document_report, log_report, looks_like_log


def sample():
    text = "[Telemetry::Event] Type: Status\n" * 3500
    return text.ljust(114700 - len("\nERROR last line"), "x") + "\nERROR last line"


class LongInputTests(unittest.TestCase):
    def test_log(self):
        text = sample()
        self.assertEqual(len(text.encode()), 114700)
        result = log_report(text)
        self.assertEqual(result["errors"], 1)
        self.assertEqual(result["hits"][0]["line"], 3502)
        self.assertTrue(looks_like_log("Web Client Logs (1).txt", text))

    def test_chunks(self):
        text = sample()
        chunks = list(sections(text))
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 60)
            self.assertLessEqual(len("\n".join(s for _, s in chunk)), 4000)
        self.assertEqual("".join(s for chunk in chunks for _, s in chunk), text.replace("\n", ""))

    def test_line_numbers_and_resume(self):
        text = "intro\n" * 60 + "\nSubmit the form."
        cache = {}
        def read(chunk):
            return dict(items=[dict(line=2)] if "Submit" in chunk else [], skipped=0)
        def write(chunk):
            if "Submit" in chunk:
                raise ValueError("temporary")
            return "summary"
        a = document_report(text, read, write, lambda *_: None, cache)
        self.assertEqual(a["items"][0]["line"], 62)
        self.assertEqual(len(a["failed"]), 1)
        b = document_report(text, lambda _: self.fail(), str, lambda *_: None, cache)
        self.assertFalse(b["failed"])
        self.assertEqual(len(b["summaries"]), 2)

    def test_upload(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(Path(__file__).with_name("dashboard.py")), default_timeout=40).run()
        app.selectbox[0].set_value("Review desk").run()
        app.file_uploader[0].upload("Web Client Logs (1).txt", sample().encode(), "text/plain").run()
        with patch("checklist.checklist", side_effect=AssertionError("unexpected inference")):
            next(b for b in app.button if b.label == "Generate notes").click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(app.metric[0].value, "3502")
        self.assertEqual(app.metric[1].value, "1")
        app.text_input(key="search_text").set_value("last line").run()
        self.assertIn("3502", app.code[0].value)

    def test_counts_beyond_preview(self):
        result = log_report("[Sync] WARN retry failed\n" * 110 + "[Sync] warning")
        self.assertEqual((result["errors"], result["warnings"]), (110, 1))
        self.assertEqual(len(result["hits"]), 100)
        self.assertEqual(result["tags"], [("Sync", 111)])

    def test_split_single_line_and_skip_empty_sections(self):
        text = "\n" * 61 + "x" * 8001
        groups = list(sections(text))
        self.assertEqual([g[-1][0] for g in groups], [62, 62, 62])
        self.assertEqual([len(g[-1][1]) for g in groups], [4000, 4000, 1])
        with self.assertRaises(ValueError):
            document_report("  \n ", None, None, None, {})
