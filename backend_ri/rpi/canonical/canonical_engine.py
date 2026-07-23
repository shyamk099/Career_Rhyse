"""
CanonicalEngine – Phase 6 Canonical Resume Engine.

Master orchestrator for Phase 6. Receives the fully populated ResumeDocument
from Phase 5 and produces a single authoritative CanonicalResume.

Phase 5 objects are NOT mutated. CanonicalResume is a separate document.
"""

import hashlib
import time
from ..models.resume_document import ResumeDocument
from ..models.canonical import CanonicalResume
from .deduplicator import Deduplicator
from .cross_reference_resolver import CrossReferenceResolver
from .candidate_profile_builder import CandidateProfileBuilder
from .career_profile_builder import CareerProfileBuilder
from .resume_scorer import ResumeScorer
from .canonical_normalizer import CanonicalNormalizer
from ..utils.logger import setup_logger

logger = setup_logger("RPI.CanonicalEngine")


class CanonicalEngine:
    """
    Phase 6 Canonical Resume Engine.

    Orchestrates:
    1. Deduplication (cross-section entity merging)
    2. Cross-reference resolution (skill ↔ experience ↔ project ↔ certification links)
    3. CandidateProfile assembly
    4. CareerProfile assembly (seniority, domain, timelines)
    5. ResumeScore generation (6 dimensions + recommendations)
    6. Final normalization pass
    """

    def __init__(self) -> None:
        self.deduplicator = Deduplicator()
        self.cross_ref_resolver = CrossReferenceResolver()
        self.candidate_profile_builder = CandidateProfileBuilder()
        self.career_profile_builder = CareerProfileBuilder()
        self.resume_scorer = ResumeScorer()
        self.canonical_normalizer = CanonicalNormalizer()

    def build(self, resume_doc: ResumeDocument) -> CanonicalResume:
        """
        Builds CanonicalResume from fully populated ResumeDocument.

        Args:
            resume_doc: ResumeDocument enriched through Phase 5.

        Returns:
            CanonicalResume — authoritative, deduplicated, cross-referenced, scored document.
        """
        logger.info(f"Phase 6 Canonical Resume Engine Started for: {resume_doc.metadata.input_file_name if resume_doc.metadata else 'Unknown'}")
        start_time = time.perf_counter()

        # Step 1: Deduplication
        entity_index, dedup_stats = self.deduplicator.run(resume_doc)

        # Step 2: Cross-reference resolution
        cross_references = self.cross_ref_resolver.resolve(entity_index, resume_doc)

        # Step 3: CandidateProfile
        candidate_profile = self.candidate_profile_builder.build(resume_doc)

        # Step 4: CareerProfile
        career_profile = self.career_profile_builder.build(resume_doc, entity_index)

        # Step 5: ResumeScore
        resume_score = self.resume_scorer.score(resume_doc)

        # Step 6: Assemble CanonicalResume
        canonical_id = self._generate_canonical_id(resume_doc)
        generated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        canonical = CanonicalResume(
            canonical_id=canonical_id,
            generated_at=generated_at,
            schema_version="6.0.0",
            candidate_profile=candidate_profile,
            career_profile=career_profile,
            resume_score=resume_score,
            cross_references=cross_references,
            deduplication_stats=dedup_stats,
            normalization_stats={},
            diagnostics={},
        )

        # Step 7: Final normalization
        canonical, norm_stats = self.canonical_normalizer.normalize(canonical)
        canonical.normalization_stats = norm_stats

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        canonical.diagnostics = {
            "processing_time_ms": round(elapsed_ms, 2),
            "schema_version": "6.0.0",
            "total_cross_reference_links": (
                sum(len(v) for v in cross_references.skill_to_experience.values()) +
                sum(len(v) for v in cross_references.skill_to_projects.values()) +
                sum(len(v) for v in cross_references.skill_to_certifications.values())
            ),
            "overall_score": resume_score.overall_score,
            "grade": resume_score.grade,
            "seniority_level": career_profile.seniority_level,
            "primary_domain": career_profile.primary_domain,
        }

        logger.info(
            f"Phase 6 Canonical Resume Engine Completed | "
            f"Score: {resume_score.overall_score} ({resume_score.grade}) | "
            f"Seniority: {career_profile.seniority_level} | "
            f"Domain: {career_profile.primary_domain} | "
            f"Time: {elapsed_ms:.2f} ms"
        )

        return canonical

    def _generate_canonical_id(self, resume_doc: ResumeDocument) -> str:
        """Generates stable canonical_id from SHA-256 of file_name + generated_at."""
        file_name = resume_doc.metadata.input_file_name if resume_doc.metadata else "unknown"
        generated_at = resume_doc.metadata.generated_at if resume_doc.metadata else ""
        raw = f"{file_name}:{generated_at}"
        return "canon_" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
