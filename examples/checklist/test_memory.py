import os
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from knowledge import catalog, remove, retrieve, save, search
from video_notes import passages


class MemoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"
        env = patch.dict(os.environ, REVIEW_DESK_DB=str(self.path))
        env.start()
        self.addCleanup(env.stop)

    def test_reopen_in_new_process(self):
        save("notice.txt", "Document", b"key", passages("Header\nBudget Friday"))
        out = subprocess.check_output([sys.executable, "-c",
                                       "from knowledge import search; print(search('budget')[0]['label'])"],
                                      cwd=Path(__file__).parent)
        self.assertEqual(out.strip(), b"Line 2")

    def test_multiple_sources_and_deletion(self):
        doc, _ = save("memo", "Document", b"memo", passages("budget\n" * 12))
        page, _ = save("https://example.org/a?token=secret#more", "Website", "budget", passages("Budget"))
        video, _ = save("clip", "Video", b"clip", [{"label": "Frame 5.000s", "text": "budget"}])
        self.assertEqual({h["id"] for h in retrieve("budget", [])}, {doc, page, video})
        self.assertEqual(search("budget", [page])[0]["title"], "https://example.org/a")
        self.assertEqual(search("budget", [video])[0]["label"], "Frame 5.000s")
        remove(page)
        self.assertEqual(search("budget", [page]), [])
        self.assertEqual(len(catalog()), 2)
        self.assertEqual(retrieve("unrelated", []), [])

    def test_video_windows(self):
        frame = dict(label="Frame 5.000s", text="Budget", image=b"never index these pixels")
        speech = dict(label="Speech 2-4s", text="Friday")
        save("clip", "Video", b"media", [frame])
        save("clip", "Video", b"media", [speech])
        self.assertEqual([r["text"] for r in search()], ["Friday", "Budget"])
        self.assertEqual(save("clip", "Video", b"media", [frame])[1], "Already saved")
        self.assertNotIn(frame["image"], self.path.read_bytes())

    def test_versioning_and_empty(self):
        for data in ("old", "new", "new"):
            save("memo", "Document", data, passages(data))
        self.assertEqual(len(catalog()), 2)
        with self.assertRaises(ValueError):
            save("empty", "Document", "", [])
        self.assertEqual(search('"" * ()'), [])

    def test_dashboard_opt_in(self):
        from streamlit.testing.v1 import AppTest

        path = str(Path(__file__).with_name("dashboard.py"))
        app = AppTest.from_file(path, default_timeout=40).run()
        app.selectbox[0].set_value("Review desk").run()
        app.toggle[0].set_value(True).run()
        self.assertFalse(self.path.exists())
        app.button(key="save_memory").click().run()
        self.assertEqual(len(catalog()), 1)
        reopened = AppTest.from_file(path, default_timeout=40).run()
        reopened.selectbox[0].set_value("Library").run()
        reopened.text_input[0].set_value("budget").run()
        self.assertTrue(any("Maya" in t.value for t in reopened.text))
        with patch("library_view.generate", return_value="Friday [1]") as model:
            reopened.button[0].click().run()
            self.assertIn("Maya", model.call_args.args[0])
        self.assertFalse(reopened.exception)

    @unittest.skipUnless(find_spec("bs4") and find_spec("certifi"), "needs links")
    def test_save_video_from_link_agent(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(str(Path(__file__).with_name("dashboard.py")), default_timeout=40).run()
        app.selectbox[0].set_value("Link Agent").run()
        app.file_uploader[0].upload("lesson.mp4", b"fakevideo", "video/mp4").run()
        app.button[0].click().run()
        app.radio[0].set_value("Frames only").run()
        with patch("link_agent.frames", return_value=[(4.25, b"")]), \
                patch("link_agent.describe", return_value="Budget slide"), patch("streamlit.image"):
            next(b for b in app.button if b.label == "Analyze video").click().run()
            app.button(key="save_memory").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(search("budget")[0]["label"], "Frame 4.250s")
