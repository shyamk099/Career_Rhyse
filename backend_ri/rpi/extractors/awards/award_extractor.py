"""
Master Modular AwardExtractor Component for Phase 5.7.
Orchestrates candidate building, sub-extractors, and AwardsProfile generation.
"""

import os
import json
from typing import List, Dict, Any, Optional
from ...models.layout import LayoutDocument, TextBlock
from ...models.section import ResumeSection
from ...models.awards import (
    AwardsIntelligence,
    AwardEntry,
    AwardsProfile,
    AwardCandidate,
    PublicationEntry,
    MembershipEntry,
    VolunteerEntry,
)
from .award_candidate_builder import AwardCandidateBuilder
from .award_detail_extractor import (
    AwardTitleExtractor,
    AwardProviderExtractor,
    AwardDateExtractor,
    AwardCategoryClassifier,
)
from ...utils.logger import setup_logger

logger = setup_logger("RPI.AwardExtractor")

RESOURCES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "resources"))

class AwardExtractor:
    """Orchestrates Phase 5.7 Awards Intelligence Engine."""

    def __init__(self) -> None:
        self.candidate_builder = AwardCandidateBuilder()
        self.title_extractor = AwardTitleExtractor()
        self.provider_extractor = AwardProviderExtractor()
        self.date_extractor = AwardDateExtractor()

        categories = self._load_json("award_categories.json")
        self.category_classifier = AwardCategoryClassifier(categories)

    def _load_json(self, filename: str) -> Any:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource {filename}: {str(e)}")
        return {}

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection]) -> AwardsIntelligence:
        logger.info(f"AwardExtractor processing awards for: {layout_doc.file_path}")

        award_sec_ids = [s.section_id for s in sections if s.section_type in ("AWARDS", "HONORS", "ACHIEVEMENTS", "PUBLICATIONS", "MEMBERSHIPS", "VOLUNTEER")]
        target_blocks: List[TextBlock] = []

        for page in layout_doc.pages:
            for b in page.blocks:
                if any(b.block_id in s.block_ids for s in sections if s.section_id in award_sec_ids):
                    target_blocks.append(b)

        if not target_blocks:
            return AwardsIntelligence()

        candidates: List[AwardCandidate] = self.candidate_builder.split_into_candidates(target_blocks, "AWARDS")
        entries: List[AwardEntry] = []
        publications: List[PublicationEntry] = []
        memberships: List[MembershipEntry] = []
        volunteers: List[VolunteerEntry] = []

        for idx, cand in enumerate(candidates, start=1):
            c_text = cand.raw_text

            # Check if publication / volunteer / membership
            if "publication" in c_text.lower() or "journal" in c_text.lower() or "paper" in c_text.lower():
                publications.append(PublicationEntry(title=c_text.splitlines()[0], url=None))
                continue
            if "volunteer" in c_text.lower() or "community service" in c_text.lower():
                volunteers.append(VolunteerEntry(organization=c_text.splitlines()[0], description=c_text))
                continue
            if "member" in c_text.lower() or "membership" in c_text.lower() or "ieee" in c_text.lower():
                memberships.append(MembershipEntry(organization=c_text.splitlines()[0]))
                continue

            a_title = self.title_extractor.extract_title(c_text, idx)
            a_provider = self.provider_extractor.extract_provider(c_text, idx)
            a_date = self.date_extractor.extract_date(c_text, idx)
            a_category = self.category_classifier.classify_category(c_text, idx)

            entry = AwardEntry(
                award_id=f"award_entry_{idx:03d}",
                award_name=a_title,
                issuing_organization=a_provider,
                award_category=a_category,
                issue_date=a_date,
                description=c_text,
                confidence=cand.confidence,
            )
            entries.append(entry)

        # Profile Metrics
        acad_count = sum(1 for e in entries if e.award_category and e.award_category.value == "Academic")
        prof_count = sum(1 for e in entries if e.award_category and e.award_category.value == "Professional")
        comp_count = sum(1 for e in entries if e.award_category and e.award_category.value == "Competition")

        org_list = list(dict.fromkeys([e.issuing_organization.value for e in entries if e.issuing_organization]))
        latest = entries[0].award_name.value if (entries and entries[0].award_name) else None

        profile = AwardsProfile(
            total_awards=len(entries),
            academic_awards=acad_count,
            professional_awards=prof_count,
            competition_awards=comp_count,
            latest_award=latest,
            organizations=org_list,
        )

        avg_conf = (sum(e.confidence for e in entries) / len(entries)) if entries else 1.0

        return AwardsIntelligence(
            awards=entries,
            publications=publications,
            memberships=memberships,
            volunteer_entries=volunteers,
            awards_profile=profile,
            overall_confidence=round(avg_conf, 2),
        )
