"""
Expanded Unit tests for Phase 5.1.1 Contact Intelligence Engine Refinement & Production Freeze.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.resume_document import ResumeDocument
from rpi.models.contact import ContactIntelligence

class TestContactIntelligence(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_full_name_scoring_accuracy(self):
        txt_path = os.path.join(self.test_dir, "resume_name.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "Praneeth Kumar Velidandla\n"
                "Software Engineer\n"
                "praneeth@example.com | +91 7893382953\n"
            )

        resume_doc = self.parser.parse(txt_path)
        ci: ContactIntelligence = resume_doc.contact_intelligence
        self.assertIsNotNone(ci.full_name)
        self.assertEqual(ci.full_name.value, "Praneeth Kumar Velidandla")

    def test_phone_deduplication_and_alternate_formats(self):
        txt_path = os.path.join(self.test_dir, "resume_phone_dup.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "John Doe\n"
                "john@example.com\n"
                "+91 7893382953\n"
                "7893382953\n"
            )

        resume_doc = self.parser.parse(txt_path)
        ci: ContactIntelligence = resume_doc.contact_intelligence
        self.assertEqual(len(ci.phones), 1)
        self.assertEqual(ci.phones[0].value, "+91 7893382953")
        self.assertIn("7893382953", ci.phones[0].alternate_formats)

    def test_location_postal_code_and_country(self):
        txt_path = os.path.join(self.test_dir, "resume_location.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "Jane Smith\n"
                "jane@domain.com\n"
                "Bengaluru, India 560045\n"
            )

        resume_doc = self.parser.parse(txt_path)
        ci: ContactIntelligence = resume_doc.contact_intelligence
        self.assertIsNotNone(ci.location)
        self.assertEqual(ci.location.city, "Bengaluru")
        self.assertEqual(ci.location.country, "India")
        self.assertEqual(ci.location.postal_code, "560045")

    def test_contact_completeness_and_dynamic_confidence(self):
        txt_path = os.path.join(self.test_dir, "resume_full_contact.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "Praneeth Kumar Velidandla\n"
                "praneeth@example.com\n"
                "+91 7893382953\n"
                "Hyderabad, Telangana\n"
                "https://linkedin.com/in/praneeth\n"
                "https://github.com/praneeth\n"
            )

        resume_doc = self.parser.parse(txt_path)
        ci: ContactIntelligence = resume_doc.contact_intelligence
        self.assertGreater(ci.completeness.score, 80)
        self.assertIn("Name", ci.completeness.available)
        self.assertIn("Email", ci.completeness.available)
        self.assertIn("Phone", ci.completeness.available)
        self.assertGreater(ci.confidence, 0.80)

    def test_phase_05_strict_output_policy(self):
        txt_path = os.path.join(self.test_dir, "sample.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\njohn.doe@gmail.com\n+1 123 456 7890")

        self.parser.parse(txt_path)
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))
        phase_05_path = os.path.join(output_dir, "phases", "phase_05.json")

        self.assertTrue(os.path.exists(phase_05_path))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "final_resume.json")))

if __name__ == "__main__":
    unittest.main()
