"""
Unit tests for Layout Analysis Engine layer.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.layout import LayoutDocument
from rpi.analyzers.layout_analyzer import LayoutAnalyzer

class TestLayoutAnalysis(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_txt_layout_analysis(self):
        txt_path = os.path.join(self.test_dir, "resume.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\n\nPROFESSIONAL SUMMARY\nSoftware Engineer with 5 years experience.\n\nEXPERIENCE\nTech Corp - Developer\n\nSKILLS\nPython, Docker, SQL")

        layout_doc = self.parser.parse(txt_path)
        from rpi.models.resume_document import ResumeDocument
        self.assertIsInstance(layout_doc, ResumeDocument)
        sec_types = [s.section_type for s in layout_doc.sections]
        self.assertIn("SUMMARY", sec_types)
        self.assertIn("EXPERIENCE", sec_types)
        self.assertIn("SKILLS", sec_types)

    def test_debug_json_creation(self):
        txt_path = os.path.join(self.test_dir, "sample.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\nSoftware Engineer")

        self.parser.parse(txt_path)
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))
        phase_03_path = os.path.join(output_dir, "phases", "phase_03.json")
        self.assertTrue(os.path.exists(phase_03_path))

if __name__ == "__main__":
    unittest.main()
