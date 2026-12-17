import unittest
from io import BytesIO

import pymupdf
from docx import Document

from modules.resume_parser import ResumeParsingError, parse_resume


class ResumeParserTests(unittest.TestCase):
    def test_extracts_docx_paragraphs_and_tables(self):
        document = Document()
        document.add_paragraph("Python and SQL experience")
        table = document.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "Power BI reporting"
        buffer = BytesIO()
        document.save(buffer)

        original, normalized = parse_resume("candidate.docx", buffer.getvalue())

        self.assertIn("Python and SQL", original)
        self.assertIn("Power BI reporting", original)
        self.assertIn("Power BI reporting", normalized)

    def test_extracts_selectable_pdf_text(self):
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), "Python developer with SQL experience")
        contents = document.tobytes()
        document.close()

        original, normalized = parse_resume("candidate.pdf", contents)

        self.assertIn("Python developer", original)
        self.assertIn("SQL experience", normalized)

    def test_rejects_unsupported_file_type(self):
        with self.assertRaisesRegex(ResumeParsingError, "PDF or DOCX"):
            parse_resume("candidate.txt", b"Python and SQL")

    def test_rejects_pdf_without_selectable_text(self):
        document = pymupdf.open()
        document.new_page()
        contents = document.tobytes()
        document.close()

        with self.assertRaisesRegex(ResumeParsingError, "No selectable text"):
            parse_resume("scanned.pdf", contents)


if __name__ == "__main__":
    unittest.main()
