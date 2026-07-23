"""
Comprehensive Unit Tests for Phase 5.6 Certification Intelligence Engine.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.resume_document import ResumeDocument
from rpi.models.certification import CertificationIntelligence

class TestCertificationIntelligence(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_certification_extraction_and_skill_mapping(self):
        txt_path = os.path.join(self.test_dir, "cert_test.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "SKILLS\n"
                "Python, AWS, Apache Spark, PostgreSQL\n\n"
                "CERTIFICATIONS\n\n"
                "AWS Certified Data Engineer Associate\n"
                "Issued: 2023\n"
                "Credential ID: AWS-DE-123456\n"
                "Verification URL: https://aws.amazon.com/verify/AWS-DE-123456\n\n"
                "Databricks Certified Data Engineer Professional\n"
                "Issued: 2022\n"
            )

        resume_doc = self.parser.parse(txt_path)
        self.assertIsInstance(resume_doc, ResumeDocument)
        cert_intel: CertificationIntelligence = resume_doc.certification_intelligence
        self.assertIsNotNone(cert_intel)

        self.assertEqual(len(cert_intel.certifications), 2)

        # First Certification
        c1 = cert_intel.certifications[0]
        self.assertEqual(c1.certification_id, "cert_entry_001")
        self.assertIsNotNone(c1.certification_name)
        self.assertEqual(c1.certification_name.value, "AWS Certified Data Engineer Associate")
        self.assertIsNotNone(c1.issuing_organization)
        self.assertEqual(c1.issuing_organization.value, "AWS")
        self.assertIsNotNone(c1.certification_category)
        self.assertEqual(c1.certification_category.value, "Cloud")
        self.assertIsNotNone(c1.credential_id)
        self.assertEqual(c1.credential_id.value, "AWS-DE-123456")
        self.assertIsNotNone(c1.verification_url)

        # Canonical Skill Mapping test (checks skill_id and skill_name cross reference)
        mapped_skills = [s.skill_name for s in c1.skills]
        self.assertIn("AWS", mapped_skills)

        # Certification Profile test
        prof = cert_intel.certification_profile
        self.assertEqual(prof.total_certifications, 2)
        self.assertIn("AWS", prof.providers)

    def test_phase_05_consolidated_output_policy(self):
        txt_path = os.path.join(self.test_dir, "sample_cert.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\njohn@example.com\nCERTIFICATIONS\nMicrosoft Certified Azure Solutions Architect")

        self.parser.parse(txt_path)
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))
        phase_05_path = os.path.join(output_dir, "phases", "phase_05.json")

        self.assertTrue(os.path.exists(phase_05_path))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "final_resume.json")))

if __name__ == "__main__":
    unittest.main()
