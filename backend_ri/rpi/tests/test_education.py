"""
Comprehensive Unit Tests for Phase 5.3 Education Intelligence Engine.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.resume_document import ResumeDocument
from rpi.models.education import EducationIntelligence

class TestEducationIntelligence(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_single_and_multiple_education_parsing(self):
        txt_path = os.path.join(self.test_dir, "edu_test.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "EDUCATION\n\n"
                "Osmania University\n"
                "Bachelor of Technology in Computer Science and Engineering\n"
                "2018 - 2022\n"
                "CGPA: 8.7 / 10.0\n"
                "First Class with Distinction\n\n"
                "Narayana Junior College\n"
                "Intermediate (MPC)\n"
                "2016 - 2018\n"
                "94.5%\n"
            )

        resume_doc = self.parser.parse(txt_path)
        self.assertIsInstance(resume_doc, ResumeDocument)
        edu_intel: EducationIntelligence = resume_doc.education_intelligence
        self.assertIsNotNone(edu_intel)
        self.assertEqual(len(edu_intel.education_entries), 2)

        # First Education (University)
        e1 = edu_intel.education_entries[0]
        self.assertEqual(e1.education_id, "edu_entry_001")
        self.assertIsNotNone(e1.institution)
        self.assertEqual(e1.institution.value, "Osmania University")
        self.assertIsNotNone(e1.degree)
        self.assertEqual(e1.degree.value, "B.Tech")
        self.assertIsNotNone(e1.specialization)
        self.assertEqual(e1.specialization.value, "Computer Science")
        self.assertIsNotNone(e1.grade)
        self.assertEqual(e1.grade.grade_value, "8.7")
        self.assertEqual(e1.grade.normalized_percentage, 87.0)
        self.assertGreater(len(e1.honors), 0)

        # Second Education (College)
        e2 = edu_intel.education_entries[1]
        self.assertEqual(e2.education_id, "edu_entry_002")
        self.assertIsNotNone(e2.degree)
        self.assertEqual(e2.degree.value, "Intermediate")

        # Timeline Verification
        self.assertEqual(edu_intel.timeline.highest_degree, "B.Tech")
        self.assertEqual(edu_intel.timeline.latest_education, "Osmania University")

    def test_phase_05_consolidated_output_policy(self):
        txt_path = os.path.join(self.test_dir, "sample_edu.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\njohn@example.com\nEDUCATION\nIIT Bombay\nMaster of Technology\n2020 - 2022")

        self.parser.parse(txt_path)
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))
        phase_05_path = os.path.join(output_dir, "phases", "phase_05.json")

        self.assertTrue(os.path.exists(phase_05_path))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "final_resume.json")))

if __name__ == "__main__":
    unittest.main()
