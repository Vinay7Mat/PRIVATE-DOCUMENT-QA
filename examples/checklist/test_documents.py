import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

from checklist import read_notice


class DocumentTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_utf8_bom(self):
        path = self.root / "notice.TXT"
        path.write_text("Send forms", encoding="utf-8-sig")
        self.assertEqual(read_notice(path), "Send forms")

    def test_unsupported(self):
        with self.assertRaisesRegex(ValueError, "Choose"):
            read_notice(self.root / "old.doc")

    def test_size_limit(self):
        path = self.root / "large.txt"
        with path.open("wb") as f:
            f.truncate(10 * 1024 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, "10 MiB"):
            read_notice(path)

    @unittest.skipUnless(find_spec("docx"), "needs python-docx")
    def test_body_order(self):
        from docx import Document

        path = self.root / "minutes.docx"
        doc = Document()
        doc.add_paragraph("Team")
        row = doc.add_table(rows=1, cols=2).rows[0]
        row.cells[0].text = "Maya"
        row.cells[1].text = "Send forms"
        doc.add_paragraph("End")
        doc.save(path)
        self.assertEqual(read_notice(path), "Team\nMaya | Send forms\nEnd")

    @unittest.skipUnless(find_spec("pypdf") and find_spec("reportlab"), "needs pypdf and reportlab")
    def test_pdf_pages(self):
        from reportlab.pdfgen.canvas import Canvas

        path = self.root / "notice.PDF"
        pdf = Canvas(str(path))
        for line in ("Maya must send forms.", "Return keys."):
            pdf.drawString(50, 700, line)
            pdf.showPage()
        pdf.save()
        self.assertEqual(read_notice(path), "Maya must send forms.\nReturn keys.")

    @unittest.skipUnless(find_spec("pypdf"), "needs pypdf")
    def test_blank_and_locked_pdf(self):
        from pypdf import PdfWriter

        path = self.root / "empty.pdf"
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        writer.write(str(path))
        with self.assertRaisesRegex(ValueError, "OCR"):
            read_notice(path)
        writer.encrypt("sample")
        writer.write(str(path))
        with self.assertRaisesRegex(ValueError, "Encrypted"):
            read_notice(path)
