import unittest
from pathlib import Path
from unittest.mock import patch

from checklist import checklist
from streamlit.testing.v1 import AppTest


def run_app():
    app = AppTest.from_file(str(Path(__file__).with_name("dashboard.py")), default_timeout=30)
    return app.run().selectbox[0].set_value("Review desk").run()


class DashboardTests(unittest.TestCase):
    def test_filter_reopen_and_replace(self):
        rows = [
            dict(line=2, action="submit the budget", owner="Maya", deadline="Friday"),
            dict(line=3, action="send the invitations", owner="Leo", deadline="June 5"),
        ]
        with patch("checklist.checklist", side_effect=lambda text: checklist(text, reader=lambda *_: rows)), \
                patch("media.summarize", return_value="Prepare the fair."):
            app = run_app()
            app.toggle[0].set_value(True).run()
            next(b for b in app.button if b.label == "Generate notes").click().run()
            self.assertFalse(app.exception)
            app.button(key="task-0").click().run()
            self.assertEqual(app.metric[1].value, "1")
            app.text_input(key="search_text").set_value("LEO").run()
            self.assertEqual(len([b for b in app.button if b.label == 'Mark complete']), 1)
            self.assertIn("invitations", app.code[0].value)
            self.assertEqual(len(app.get("download_button")), 2)
            self.assertEqual(len(app.session_state["workspace"]["report"]["items"]), 2)
            app.text_input(key="search_text").set_value("").run()
            app.radio[0].set_value("Completed").run()
            app.button(key="task-0").click().run()
            self.assertEqual(app.metric[1].value, "0")
            app.file_uploader[0].upload("new.txt", b"Different notice", "text/plain").run()
            self.assertNotIn("report", app.session_state["workspace"])
            self.assertIn("Different notice", app.code[0].value)

    def test_recording_path(self):
        with patch("media.decode", side_effect=ValueError("No audio track")):
            app = run_app()
            app.file_uploader[0].upload("clip.mp4", b"invalid", "video/mp4").run()
            next(b for b in app.button if b.label == "Transcribe").click().run()
            self.assertIn("No audio track", app.error[0].value)
            self.assertFalse(app.exception)

    def test_transcript_and_analysis(self):
        from types import SimpleNamespace

        segments = [dict(text="Return keys.", start=65, end=68)]
        result = dict(items=[dict(action="Return keys", owner=None, deadline=None, line=1,
                                  start=65, end=68, source="Return keys.")],
                      summaries=[dict(start=65, text="Keys")], skipped=0)
        fake = SimpleNamespace(WhisperModel=lambda *args, **kwargs: object())
        with patch.dict("sys.modules", {"faster_whisper": fake}), \
                patch("media.decode", return_value=[]), patch("media.transcribe", return_value=segments), \
                patch("media.analyze", return_value=result):
            app = run_app()
            app.file_uploader[0].upload("request.wav", b"sample", "audio/wav").run()
            next(b for b in app.button if b.label == "Transcribe").click().run()
            self.assertIn("01:05", app.code[0].value)
            next(b for b in app.button if b.label == "Generate notes").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.metric[0].value, "1")
            self.assertEqual(app.metric[2].value, "1")
