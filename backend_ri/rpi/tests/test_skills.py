"""
Comprehensive Unit Tests for Phase 5.4 Skills Intelligence Engine.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.resume_document import ResumeDocument
from rpi.models.skills import SkillsIntelligence

class TestSkillsIntelligence(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_skills_extraction_and_alias_normalization(self):
        txt_path = os.path.join(self.test_dir, "skills_test.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "SUMMARY\n"
                "Senior Data Engineer skilled in Python3, PySpark, and PostgreSQL.\n\n"
                "SKILLS\n"
                "Languages: Python, Java, SQL\n"
                "Cloud: AWS, Docker, Kubernetes\n"
                "Databases: Postgres, MongoDB\n\n"
                "EXPERIENCE\n"
                "Accenture - Software Engineer\n"
                "2021 - Present\n"
                "Developed PySpark ETL pipelines on AWS EC2 and PostgreSQL.\n"
            )

        resume_doc = self.parser.parse(txt_path)
        self.assertIsInstance(resume_doc, ResumeDocument)
        skills_intel: SkillsIntelligence = resume_doc.skills_intelligence
        self.assertIsNotNone(skills_intel)

        skill_map = {s.skill_name: s for s in skills_intel.skills}
        self.assertIn("Python", skill_map)
        self.assertIn("Apache Spark", skill_map)
        self.assertIn("PostgreSQL", skill_map)
        self.assertIn("AWS", skill_map)

        # PySpark -> Apache Spark alias normalization test
        spark_entry = skill_map["Apache Spark"]
        self.assertEqual(spark_entry.normalized_skill, "Apache Spark")
        self.assertGreaterEqual(spark_entry.mentioned_count, 2)
        self.assertTrue(any("Summary" in loc or "Skills" in loc or "Experience" in loc for loc in spark_entry.source_locations))

        # Skill Profile test
        prof = skills_intel.skill_profile
        self.assertGreater(prof.total_skills, 0)
        self.assertIn("Python", prof.programming_languages)
        self.assertIn("PostgreSQL", prof.databases)
        self.assertEqual(prof.primary_domain, "Data Engineering")

    def test_phase_05_consolidated_output_policy(self):
        txt_path = os.path.join(self.test_dir, "sample_skills.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\njohn@example.com\nSKILLS\nPython, Docker, React")

        self.parser.parse(txt_path)
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))
        phase_05_path = os.path.join(output_dir, "phases", "phase_05.json")

        self.assertTrue(os.path.exists(phase_05_path))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "final_resume.json")))

if __name__ == "__main__":
    unittest.main()
