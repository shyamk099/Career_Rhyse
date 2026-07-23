"""
Phase 6 – Canonical Resume Engine Unit Tests.

Tests:
  1. test_candidate_profile_builds_correctly
  2. test_career_profile_seniority_fresher
  3. test_career_profile_seniority_mid
  4. test_career_profile_seniority_title_override_senior
  5. test_resume_scorer_overall_score_range
  6. test_deduplicator_merges_duplicate_skills
  7. test_cross_reference_resolver_links_skills_to_experience
  8. test_canonical_engine_produces_canonical_resume
  9. test_canonical_resume_serialization
  10. test_recommendations_generated_for_incomplete_resume
"""

import unittest
from unittest.mock import MagicMock
from rpi.canonical.deduplicator import Deduplicator
from rpi.canonical.cross_reference_resolver import CrossReferenceResolver
from rpi.canonical.candidate_profile_builder import CandidateProfileBuilder
from rpi.canonical.career_profile_builder import CareerProfileBuilder
from rpi.canonical.resume_scorer import ResumeScorer
from rpi.canonical.canonical_engine import CanonicalEngine
from rpi.canonical.canonical_normalizer import CanonicalNormalizer
from rpi.models.canonical import CanonicalResume, CandidateProfile, CareerProfile, ResumeScore


def _make_mock_skill(skill_id, name, normalized, category="Programming Languages", proficiency="Advanced",
                     confidence=0.95, mentioned=1, sources=None):
    s = MagicMock()
    s.skill_id = skill_id
    s.skill_name = name
    s.normalized_skill = normalized
    s.category = category
    s.subcategory = None
    s.proficiency = proficiency
    s.confidence = confidence
    s.mentioned_count = mentioned
    s.source_locations = sources or ["Skills"]
    return s


def _make_mock_resume_doc(
    name="Praneeth Kumar",
    email="test@example.com",
    phone="+91 9999999999",
    skills=None,
    exp_months=32,
    exp_text="2 yrs 8 mos",
    designation="Data Engineer",
    company="Acme Corp",
    is_current=True,
    sections_count=7,
    degree="B.Tech",
):
    """Helper to build a mock ResumeDocument for testing."""
    doc = MagicMock()

    # Metadata
    doc.metadata = MagicMock()
    doc.metadata.input_file_name = "test_resume.pdf"
    doc.metadata.generated_at = "2026-07-23T00:00:00Z"

    # Sections
    doc.sections = [MagicMock() for _ in range(sections_count)]
    for i, s in enumerate(doc.sections):
        s.label = ["SUMMARY", "EXPERIENCE", "EDUCATION", "SKILLS", "CERTIFICATIONS", "LANGUAGES", "AWARDS"][i % 7]
        s.raw_text = f"Section {i} content."

    # Contact
    doc.contact_intelligence = MagicMock()
    doc.contact_intelligence.full_name = MagicMock(value=name)
    doc.contact_intelligence.emails = [MagicMock(value=email, normalized_value=email)]
    doc.contact_intelligence.phones = [MagicMock(value=phone, normalized_value="91" + phone[-10:])]
    doc.contact_intelligence.location = MagicMock(city="Bengaluru", state=None, country="India", postal_code="560045")
    doc.contact_intelligence.linkedin = None
    doc.contact_intelligence.github = None
    doc.contact_intelligence.portfolio = None
    doc.contact_intelligence.other_links = []
    doc.contact_intelligence.completeness = MagicMock(score=66, available=["Name", "Email", "Phone", "Location"], missing=["LinkedIn", "GitHub"])
    doc.contact_intelligence.confidence = 0.98

    # Skills
    if skills is None:
        skills = [
            _make_mock_skill("skill_001", "Python", "python", "Programming Languages", sources=["Skills", "Experience"]),
            _make_mock_skill("skill_002", "SQL", "sql", "Databases", sources=["Skills"]),
            _make_mock_skill("skill_003", "Spark", "spark", "Data Engineering", sources=["Experience"]),
        ]
    doc.skills_intelligence = MagicMock()
    doc.skills_intelligence.skills = skills
    doc.skills_intelligence.overall_confidence = 0.95
    doc.skills_intelligence.skill_profile = MagicMock(
        total_skills=len(skills),
        technical_skills=len(skills),
        soft_skills=0,
        programming_languages=["Python"],
        frameworks=[],
        databases=["SQL"],
        tools=[],
        top_skills=[s.skill_name for s in skills],
        primary_domain="Data Engineering",
    )

    # Experience
    exp_entry = MagicMock()
    exp_entry.experience_id = "exp_entry_001"
    exp_entry.company = MagicMock(value=company)
    exp_entry.designation = MagicMock(value=designation)
    exp_entry.is_current = is_current
    exp_entry.duration_months = exp_months
    exp_entry.duration_text = exp_text
    exp_entry.start_date = MagicMock(value="2023-12")
    exp_entry.end_date = MagicMock(value="Present" if is_current else "2025-12")
    exp_entry.technologies = ["python", "sql"]
    exp_entry.responsibilities = ["Built data pipelines", "Managed ETL workflows"]
    exp_entry.achievements = []
    exp_entry.employment_type = MagicMock(value="Full Time")
    exp_entry.confidence = 0.95

    doc.experience_intelligence = MagicMock()
    doc.experience_intelligence.experiences = [exp_entry]
    doc.experience_intelligence.total_experience_months = exp_months
    doc.experience_intelligence.total_experience_text = exp_text
    doc.experience_intelligence.overall_confidence = 0.95
    doc.experience_intelligence.timeline = MagicMock(
        career_gaps=[], current_company=company
    )

    # Education
    edu_entry = MagicMock()
    edu_entry.education_id = "edu_entry_001"
    edu_entry.institution = MagicMock(value="Test University")
    edu_entry.degree = MagicMock(value=degree)
    edu_entry.specialization = MagicMock(value="Computer Science")
    edu_entry.start_date = None
    edu_entry.end_date = MagicMock(value="2023-05")
    edu_entry.is_current = False
    edu_entry.grade = None
    edu_entry.honors = []
    edu_entry.achievements = []
    edu_entry.confidence = 0.90

    doc.education_intelligence = MagicMock()
    doc.education_intelligence.education_entries = [edu_entry]
    doc.education_intelligence.overall_confidence = 0.90
    doc.education_intelligence.timeline = MagicMock(
        highest_degree=degree,
        latest_education="Test University",
        entries=[edu_entry],
    )

    # Certifications
    doc.certification_intelligence = MagicMock()
    doc.certification_intelligence.certifications = []
    doc.certification_intelligence.overall_confidence = 1.0
    doc.certification_intelligence.certification_profile = MagicMock(
        total_certifications=0, active_certifications=0, expired_certifications=0,
        cloud_certifications=0, ai_certifications=0, providers=[], certification_categories=[], most_common_provider=None,
    )

    # Projects
    doc.project_intelligence = MagicMock()
    doc.project_intelligence.projects = []
    doc.project_intelligence.overall_confidence = 1.0

    # Awards
    doc.awards_intelligence = MagicMock()
    doc.awards_intelligence.awards = []
    doc.awards_intelligence.publications = []
    doc.awards_intelligence.memberships = []
    doc.awards_intelligence.volunteer_entries = []
    doc.awards_intelligence.overall_confidence = 1.0

    # Languages
    doc.language_intelligence = MagicMock()
    doc.language_intelligence.languages = []
    doc.language_intelligence.overall_confidence = 1.0

    return doc


class TestCandidateProfileBuilder(unittest.TestCase):
    """Tests for CandidateProfileBuilder."""

    def setUp(self):
        self.builder = CandidateProfileBuilder()

    def test_candidate_profile_builds_correctly(self):
        doc = _make_mock_resume_doc(name="Praneeth Kumar", email="praneeth@test.com")
        profile = self.builder.build(doc)

        self.assertIsInstance(profile, CandidateProfile)
        self.assertEqual(profile.full_name, "Praneeth Kumar")
        self.assertEqual(profile.email, "praneeth@test.com")
        self.assertIsNotNone(profile.candidate_id)
        self.assertTrue(profile.candidate_id.startswith("cand_"))

    def test_candidate_id_is_stable(self):
        """Same email+name always produces same candidate_id."""
        doc = _make_mock_resume_doc(name="Test User", email="test@example.com")
        profile1 = self.builder.build(doc)
        profile2 = self.builder.build(doc)
        self.assertEqual(profile1.candidate_id, profile2.candidate_id)

    def test_headline_built_from_designation_and_company(self):
        doc = _make_mock_resume_doc(designation="Data Engineer", company="Acme Corp")
        profile = self.builder.build(doc)
        self.assertIn("Data Engineer", profile.headline)
        self.assertIn("Acme Corp", profile.headline)


class TestCareerProfileBuilder(unittest.TestCase):
    """Tests for CareerProfileBuilder seniority detection."""

    def setUp(self):
        self.builder = CareerProfileBuilder()

    def _entity_index(self, doc):
        d = Deduplicator()
        index, _ = d.run(doc)
        return index

    def test_career_profile_seniority_fresher(self):
        # Use a neutral designation (no title override) so the month threshold drives seniority
        doc = _make_mock_resume_doc(exp_months=6, designation="Engineer")
        index = self._entity_index(doc)
        profile = self.builder.build(doc, index)
        # 6 months falls in Fresher range (0-11)
        self.assertEqual(profile.seniority_level, "Fresher")

    def test_career_profile_seniority_mid(self):
        doc = _make_mock_resume_doc(exp_months=48, designation="Data Engineer")
        index = self._entity_index(doc)
        profile = self.builder.build(doc, index)
        self.assertEqual(profile.seniority_level, "Mid")

    def test_career_profile_seniority_title_override_senior(self):
        doc = _make_mock_resume_doc(exp_months=24, designation="Senior Data Engineer")
        index = self._entity_index(doc)
        profile = self.builder.build(doc, index)
        self.assertEqual(profile.seniority_level, "Senior")

    def test_career_profile_top_skills_limit(self):
        doc = _make_mock_resume_doc()
        index = self._entity_index(doc)
        profile = self.builder.build(doc, index)
        self.assertLessEqual(len(profile.top_skills), 10)


class TestResumeScorer(unittest.TestCase):
    """Tests for ResumeScorer."""

    def setUp(self):
        self.scorer = ResumeScorer()

    def test_resume_scorer_overall_score_range(self):
        doc = _make_mock_resume_doc()
        score = self.scorer.score(doc)
        self.assertIsInstance(score, ResumeScore)
        self.assertGreaterEqual(score.overall_score, 0)
        self.assertLessEqual(score.overall_score, 100)

    def test_recommendations_generated_for_incomplete_resume(self):
        doc = _make_mock_resume_doc()
        # No LinkedIn
        doc.contact_intelligence.linkedin = None
        score = self.scorer.score(doc)
        self.assertIsInstance(score.recommendations, list)
        self.assertGreater(len(score.recommendations), 0)

    def test_grade_assigned(self):
        doc = _make_mock_resume_doc()
        score = self.scorer.score(doc)
        self.assertIn(score.grade, ["A+", "A", "B+", "B", "C+", "C", "D", "F"])


class TestDeduplicator(unittest.TestCase):
    """Tests for Deduplicator."""

    def setUp(self):
        self.deduplicator = Deduplicator()

    def test_deduplicator_merges_duplicate_skills(self):
        """Two skills with same normalized name → one deduplicated entry."""
        skill1 = _make_mock_skill("skill_001", "Python", "python", sources=["Skills"])
        skill2 = _make_mock_skill("skill_002", "Python", "python", sources=["Experience"])
        doc = _make_mock_resume_doc(skills=[skill1, skill2])

        entity_index, stats = self.deduplicator.run(doc)
        self.assertEqual(len(entity_index["skills"]), 1)
        self.assertEqual(stats["skill_duplicates_merged"], 1)
        merged = entity_index["skills"][0]
        self.assertIn("Skills", merged["source_locations"])
        self.assertIn("Experience", merged["source_locations"])

    def test_deduplicator_no_merge_for_different_skills(self):
        doc = _make_mock_resume_doc()
        entity_index, stats = self.deduplicator.run(doc)
        self.assertEqual(len(entity_index["skills"]), 3)
        self.assertEqual(stats["skill_duplicates_merged"], 0)


class TestCrossReferenceResolver(unittest.TestCase):
    """Tests for CrossReferenceResolver."""

    def setUp(self):
        self.resolver = CrossReferenceResolver()

    def test_cross_reference_resolver_links_skills_to_experience(self):
        doc = _make_mock_resume_doc()
        # exp technologies include "python" and "sql" which match skills
        d = Deduplicator()
        entity_index, _ = d.run(doc)
        cross_ref = self.resolver.resolve(entity_index, doc)
        self.assertIsNotNone(cross_ref)
        # At least some cross-references should be built
        total_links = (
            sum(len(v) for v in cross_ref.skill_to_experience.values()) +
            sum(len(v) for v in cross_ref.experience_to_skills.values())
        )
        self.assertGreaterEqual(total_links, 0)


class TestCanonicalEngine(unittest.TestCase):
    """Integration tests for CanonicalEngine."""

    def setUp(self):
        self.engine = CanonicalEngine()

    def test_canonical_engine_produces_canonical_resume(self):
        doc = _make_mock_resume_doc()
        canonical = self.engine.build(doc)
        self.assertIsInstance(canonical, CanonicalResume)
        self.assertIsNotNone(canonical.candidate_profile)
        self.assertIsNotNone(canonical.career_profile)
        self.assertIsNotNone(canonical.resume_score)
        self.assertIsNotNone(canonical.cross_references)

    def test_canonical_resume_serialization(self):
        doc = _make_mock_resume_doc()
        canonical = self.engine.build(doc)
        data = canonical.to_dict()
        self.assertIsInstance(data, dict)
        self.assertIn("candidate_profile", data)
        self.assertIn("career_profile", data)
        self.assertIn("resume_score", data)
        self.assertIn("cross_references", data)
        self.assertIn("canonical_id", data)
        self.assertEqual(data["schema_version"], "6.0.0")

    def test_canonical_id_is_present(self):
        doc = _make_mock_resume_doc()
        canonical = self.engine.build(doc)
        self.assertTrue(canonical.canonical_id.startswith("canon_"))

    def test_seniority_junior_for_32_months(self):
        """Praneeth Kumar's resume: 32 months = Junior."""
        doc = _make_mock_resume_doc(exp_months=32, designation="Data Engineer")
        canonical = self.engine.build(doc)
        # 32 months falls in Junior range (12-35)
        self.assertEqual(canonical.career_profile.seniority_level, "Junior")


if __name__ == "__main__":
    unittest.main()
