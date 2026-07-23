"""
Comprehensive Unit Tests for Phase 5.2 Experience Intelligence Engine & Final Contact Fix.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.resume_document import ResumeDocument
from rpi.models.contact import ContactIntelligence
from rpi.models.experience import ExperienceIntelligence

class TestExperienceIntelligence(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_contact_entity_ids_and_line_reconstruction(self):
        txt_path = os.path.join(self.test_dir, "contact_test.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "Praneeth Kumar Velidandla\n"
                "praneeth@example.com | +91 7893382953\n"
                "https://linkedin.com/in/praneeth\n"
            )

        resume_doc = self.parser.parse(txt_path)
        ci: ContactIntelligence = resume_doc.contact_intelligence
        self.assertIsNotNone(ci.full_name)
        self.assertEqual(ci.full_name.entity_id, "contact_name_001")
        self.assertEqual(ci.full_name.value, "Praneeth Kumar Velidandla")
        self.assertEqual(ci.emails[0].entity_id, "contact_email_001")
        self.assertEqual(ci.phones[0].entity_id, "contact_phone_001")
        self.assertEqual(ci.linkedin.entity_id, "contact_linkedin_001")

    def test_single_and_multiple_experience_parsing(self):
        txt_path = os.path.join(self.test_dir, "exp_test.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "WORK EXPERIENCE\n\n"
                "Acme Technologies Inc.\n"
                "Senior Software Engineer\n"
                "Jan 2022 - Present\n"
                "- Architected microservices with Python, FastAPI, Docker, and AWS.\n"
                "- Reduced API latency by 45% using Redis caching.\n\n"
                "Beta Solutions Ltd\n"
                "Software Engineer\n"
                "06/2019 - 12/2021\n"
                "- Built data pipelines using Spark, Kafka, and SQL.\n"
                "- Improved test coverage to 90%.\n"
            )

        resume_doc = self.parser.parse(txt_path)
        exp_intel: ExperienceIntelligence = resume_doc.experience_intelligence
        self.assertIsNotNone(exp_intel)
        self.assertEqual(len(exp_intel.experiences), 2)

        # First Experience (Acme)
        e1 = exp_intel.experiences[0]
        self.assertEqual(e1.experience_id, "exp_entry_001")
        self.assertIsNotNone(e1.company)
        self.assertEqual(e1.company.value, "Acme Technologies Inc.")
        self.assertIsNotNone(e1.designation)
        self.assertEqual(e1.designation.value, "Senior Software Engineer")
        self.assertTrue(e1.is_current)
        self.assertEqual(e1.start_date.value, "2022-01")
        self.assertEqual(e1.end_date.value, "Present")
        self.assertGreater(len(e1.technologies), 0)
        tech_vals = [t.value.lower() for t in e1.technologies]
        self.assertIn("python", tech_vals)
        self.assertIn("fastapi", tech_vals)
        self.assertIn("docker", tech_vals)
        self.assertGreater(len(e1.achievements), 0)
        self.assertIn("Reduced API latency by 45% using Redis caching.", e1.achievements)

        # Second Experience (Beta)
        e2 = exp_intel.experiences[1]
        self.assertEqual(e2.experience_id, "exp_entry_002")
        self.assertEqual(e2.start_date.value, "2019-06")
        self.assertEqual(e2.end_date.value, "2021-12")
        self.assertFalse(e2.is_current)

    def test_phase_05_consolidated_output_policy(self):
        txt_path = os.path.join(self.test_dir, "sample_full.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\njohn@example.com\nWORK EXPERIENCE\nGamma Inc\nSoftware Engineer\nJan 2021 - Jan 2023\n- Built system")

        self.parser.parse(txt_path)
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))
        phase_05_path = os.path.join(output_dir, "phases", "phase_05.json")

        self.assertTrue(os.path.exists(phase_05_path))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "final_resume.json")))

if __name__ == "__main__":
    unittest.main()
