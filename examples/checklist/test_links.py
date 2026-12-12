import unittest
from importlib.util import find_spec
from unittest.mock import patch

from video_notes import evidence, passages


class RetrievalTests(unittest.TestCase):
    def test_original_line(self):
        rows = passages("One\n\nTwo\n" + "more words " * 120)
        self.assertEqual(rows[1]["label"], "Line 3")
        self.assertTrue(all(len(row["text"]) <= 650 for row in rows))

    def test_relevant_excerpt(self):
        rows = passages("intro\n" * 20 + "budget Friday")
        self.assertIn((21, rows[-1]), evidence(rows, "budget"))


@unittest.skipUnless(find_spec("bs4") and find_spec("certifi"), "install requirements-links.txt")
class SourceTests(unittest.TestCase):
    def test_unsafe_addresses(self):
        from link_source import parse, public_ip

        for url in ("file:///tmp/x", "http://example.org", "https://name@example.org", "https://example.org:99"):
            with self.assertRaises(ValueError):
                parse(url)
        for ip in ("127.0.0.1", "::1", "10.0.2.4", "169.254.169.254"):
            with self.assertRaises(ValueError):
                public_ip(ip)

    def test_video_urls(self):
        from link_source import parse, youtube_id

        for url in ("https://youtu.be/abcdefghijk", "https://www.youtube.com/watch?v=abcdefghijk"):
            self.assertEqual(youtube_id(parse(url)), "abcdefghijk")

    def test_github_and_article(self):
        from link_source import source

        with patch("link_source.fetch", return_value=(b"Hello", "text/plain", "test")) as fetch:
            self.assertEqual(source("https://github.com/example/project")[1], "Hello")
            self.assertEqual(fetch.call_args.args[0], "https://api.github.com/repos/example/project/readme")
        with patch("link_source.fetch", return_value=(b"<main>Body<script>x</script></main>", "text/html", "test")):
            self.assertEqual(source("https://example.org")[1], "Body")

    def test_dashboard(self):
        from streamlit.testing.v1 import AppTest
        from pathlib import Path

        app = AppTest.from_file(str(Path(__file__).with_name("dashboard.py")), default_timeout=30).run()
        app.selectbox[0].set_value("Link Agent").run()
        app.text_input[0].set_value("https://example.org").run()
        with patch("link_agent.source", return_value=("text", "Budget on Monday", "https://example.org")):
            app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.session_state["link_notes"]["page"]), 1)
