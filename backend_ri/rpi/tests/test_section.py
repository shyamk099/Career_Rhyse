"""
Unit tests for Refactored Phase 4 Intelligent Section Detection Engine.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.resume_document import ResumeDocument
from rpi.analyzers.section_detector import SectionDetector

class TestSectionDetection(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_section_detection_txt(self):
        txt_path = os.path.join(self.test_dir, "resume.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "John Doe\njohn@example.com\n\n"
                "PROFESSIONAL SUMMARY\nExperienced Software Engineer.\n\n"
                "WORK EXPERIENCE\nSenior Developer at Tech Corp.\n\n"
                "EDUCATION\nBS Computer Science\n\n"
                "SKILLS\nPython, Docker, FastApi\n"
            )

        resume_doc = self.parser.parse(txt_path)
        self.assertIsInstance(resume_doc, ResumeDocument)
        self.assertGreater(len(resume_doc.sections), 0)

        # Check for canonical section types
        sec_types = [s.section_type for s in resume_doc.sections]
        self.assertTrue("CONTACT" in sec_types or "HEADER" in sec_types)
        self.assertIn("SUMMARY", sec_types)
        self.assertIn("EXPERIENCE", sec_types)
        self.assertIn("EDUCATION", sec_types)
        self.assertIn("SKILLS", sec_types)

        # Check section title vs canonical type mapping
        exp_sec = next(s for s in resume_doc.sections if s.section_type == "EXPERIENCE")
        self.assertEqual(exp_sec.section_type, "EXPERIENCE")
        self.assertEqual(exp_sec.title, "WORK EXPERIENCE")

    def test_consolidated_outputs_generated(self):
        txt_path = os.path.join(self.test_dir, "sample.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\n\nTECHNICAL SKILLS\nPython")

        self.parser.parse(txt_path)
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))

        # Verify strict production output architecture
        self.assertTrue(os.path.exists(os.path.join(output_dir, "final_resume.json")))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "phases", "phase_02.json")))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "phases", "phase_03.json")))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "phases", "phase_035.json")))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "phases", "phase_04.json")))

if __name__ == "__main__":
    unittest.main()
