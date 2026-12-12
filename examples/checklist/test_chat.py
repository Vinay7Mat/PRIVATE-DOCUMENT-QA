import io
import unittest
from unittest.mock import patch
from pathlib import Path
from docx import Document
from streamlit.testing.v1 import AppTest
from assistant_view import respond
from document_qa import answer


class ChatTests(unittest.TestCase):
    def test_resume(self):
        doc = Document()
        for line in ["Divya", "Professional Experience", "Senior Data Analyst | Example Inc.",
                     "March 2024 - Present", "Builds sales dashboards.", "Former role 2020-2023"]:
            doc.add_paragraph(line)
        data = io.BytesIO()
        doc.save(data)
        app = AppTest.from_file(str(Path(__file__).with_name("dashboard.py")), default_timeout=60).run()
        app.file_uploader[0].upload("sample.docx", data.getvalue(),
                                   "application/vnd.openxmlformats-officedocument.wordprocessingml.document").run()
        self.assertFalse(app.exception)
        app.chat_input[0].set_value("what does Divya do now?").run()
        self.assertFalse(app.exception)
        result = app.session_state["conversation"][0]
        self.assertIn("Senior Data Analyst", result[1])
        self.assertTrue(any("sample.docx / line 4" in s for s in result[2]))
        with patch("assistant_view.respond", return_value=("Sales [5]", [])) as mocked:
            app.chat_input[0].set_value("What does she build?").run()
            self.assertIn("Divya", mocked.call_args.args[2][0][0])
        self.assertEqual(len(app.session_state["conversation"]), 2)

    def test_multiple_sources(self):
        answer_text, refs = respond([("first", "Asha\nDesigner 2023 - Present"),
                                     ("second", "Divya\nData Analyst 2024 - Present")],
                                    "What does Divya do now?", [])
        self.assertIn("Data Analyst", answer_text)
        self.assertNotIn("Designer", answer_text)
        self.assertTrue(all("second" in r for r in refs))

    def test_no_model(self):
        result, refs = answer("Maya works in engineering.", "Where does Maya work?",
                              writer=lambda _: 1 / 0)
        self.assertIn("could not answer", result)
        self.assertIn("engineering", refs[0][1])
