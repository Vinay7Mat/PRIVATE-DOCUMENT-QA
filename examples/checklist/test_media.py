import unittest
from types import SimpleNamespace

from media import analyze, batches, decode, transcribe, transcript


def segment(i):
    return dict(start=i, end=i + 1, text="Send forms.")


class RecordingTests(unittest.TestCase):
    def test_invalid_input(self):
        for data, extension in [(b"", "wav"), (b"x", "exe")]:
            with self.assertRaises(ValueError):
                decode(data, extension)

    def test_no_speech(self):
        engine = SimpleNamespace(transcribe=lambda *args, **kwargs: ([], None))
        with self.assertRaisesRegex(ValueError, "No speech"):
            transcribe(None, engine)

    def test_transcript(self):
        self.assertEqual(transcript([segment(62)]), "[01:02 - 01:03] Send forms.")

    def test_character_budget(self):
        rows = [dict(segment(0), text="x" * 4000), segment(1)]
        self.assertEqual(list(batches(rows)), [rows[:1], rows[1:]])

    def test_global_timestamps(self):
        rows = [segment(i) for i in range(61)]

        def read(text, model):
            return {"items": [{"line": 1, "source": text.splitlines()[0]}], "skipped": 1}

        report = analyze(rows, read, lambda _: "Summary")
        self.assertEqual([r["line"] for r in report["items"]], [1, 61])
        self.assertEqual([r["start"] for r in report["items"]], [0, 60])
        self.assertEqual(report["skipped"], 2)
        self.assertEqual(len(report["summaries"]), 2)
