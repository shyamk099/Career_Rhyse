"""
Comprehensive Unit Tests for Phase 5.7 Awards & Languages Intelligence Engine.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.resume_document import ResumeDocument
from rpi.models.awards import AwardsIntelligence
from rpi.models.languages import LanguageIntelligence

class TestAwardsAndLanguagesIntelligence(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_awards_and_languages_extraction(self):
        txt_path = os.path.join(self.test_dir, "awards_lang_test.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(
                "AWARDS & HONORS\n\n"
                "Hackathon Winner - 1st Place\n"
                "Issued by: Tech Corp\n"
                "Date: 2022\n\n"
                "Dean's List Academic Honor\n"
                "Issued by: University\n\n"
                "LANGUAGES\n\n"
                "English (Native), Hindi (Fluent), Telugu (Professional)\n"
            )

        resume_doc = self.parser.parse(txt_path)
        self.assertIsInstance(resume_doc, ResumeDocument)

        # Awards Intelligence Test
        awards_intel: AwardsIntelligence = resume_doc.awards_intelligence
        self.assertIsNotNone(awards_intel)
        self.assertGreaterEqual(len(awards_intel.awards), 2)

        a1 = awards_intel.awards[0]
        self.assertEqual(a1.award_id, "award_entry_001")
        self.assertIsNotNone(a1.award_name)
        self.assertIsNotNone(a1.award_category)

        awards_prof = awards_intel.awards_profile
        self.assertGreaterEqual(awards_prof.total_awards, 2)

        # Languages Intelligence Test
        lang_intel: LanguageIntelligence = resume_doc.language_intelligence
        self.assertIsNotNone(lang_intel)
        self.assertGreaterEqual(len(lang_intel.languages), 2)

        lang_names = [l.language_name.value for l in lang_intel.languages]
        self.assertIn("English", lang_names)
        self.assertIn("Hindi", lang_names)

        lang_prof = lang_intel.language_profile
        self.assertTrue(lang_prof.multilingual)
        self.assertIn("English", lang_prof.native_languages)

    def test_phase_05_consolidated_output_policy(self):
        txt_path = os.path.join(self.test_dir, "sample_awards.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\njohn@example.com\nAWARDS\nEmployee of the Month\nLANGUAGES\nEnglish, Spanish")

        self.parser.parse(txt_path)
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))
        phase_05_path = os.path.join(output_dir, "phases", "phase_05.json")

        self.assertTrue(os.path.exists(phase_05_path))
        self.assertTrue(os.path.exists(os.path.join(output_dir, "final_resume.json")))

if __name__ == "__main__":
    unittest.main()
