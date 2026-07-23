"""
Comprehensive Unit Tests for Phase 5.5 Project Intelligence Engine.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.resume_document import ResumeDocument
from rpi.models.project import ProjectIntelligence

class TestProjectIntelligence(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_project_extraction_and_domain_classification(self):
        txt_path = os.path.join(self.test_dir, "project_test.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "PROJECTS\n\n"
                "Real-Time Data Streaming Engine\n"
                "Role: Lead Data Engineer\n"
                "2022 - 2023\n"
                "GitHub: https://github.com/example/streaming-engine\n"
                "Built high-throughput ETL data pipelines using PySpark, Kafka, and PostgreSQL on AWS EC2.\n"
                "Improved system throughput by 40%.\n\n"
                "Smart ATS Resume Parser\n"
                "Academic Capstone Project\n"
                "2021 - 2022\n"
                "Developed intelligent document extraction pipeline using Python and React.\n"
            )

        resume_doc = self.parser.parse(txt_path)
        self.assertIsInstance(resume_doc, ResumeDocument)
        proj_intel: ProjectIntelligence = resume_doc.project_intelligence
        self.assertIsNotNone(proj_intel)

        self.assertEqual(len(proj_intel.projects), 2)

        # First Project
        p1 = proj_intel.projects[0]
        self.assertEqual(p1.project_id, "proj_entry_001")
        self.assertIsNotNone(p1.project_name)
        self.assertEqual(p1.project_name.value, "Real-Time Data Streaming Engine")
        self.assertIsNotNone(p1.role)
        self.assertEqual(p1.role.value, "Lead Data Engineer")
        self.assertIsNotNone(p1.domain)
        self.assertEqual(p1.domain.value, "Data Engineering")
        self.assertIsNotNone(p1.github_url)
        self.assertEqual(p1.github_url.value, "https://github.com/example/streaming-engine")

        # Canonical Technology Linkage test
        tech_names = [t.value for t in p1.technologies]
        self.assertTrue("PySpark" in tech_names or "Apache Spark" in tech_names)

        # Responsibilities vs Achievements Separation test
        self.assertGreater(len(p1.achievements), 0)

        # Profile test
        prof = proj_intel.project_profile
        self.assertEqual(prof.total_projects, 2)
        self.assertEqual(prof.github_projects, 1)
        self.assertEqual(prof.primary_project_domain, "Data Engineering")

    def test_phase_05_consolidated_output_policy(self):
        txt_path = os.path.join(self.test_dir, "sample_proj.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\njohn@example.com\nPROJECTS\nAI Chatbot\nBuilt Python NLP model.")

        self.parser.parse(txt_path)
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))
        phase_05_path = os.path.join(output_dir, "phases", "phase_05.json")

        self.assertTrue(os.path.exists(phase_05_path))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "final_resume.json")))

if __name__ == "__main__":
    unittest.main()
