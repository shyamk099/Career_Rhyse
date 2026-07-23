"""
Master Modular CertificationExtractor Component for Phase 5.6.
Orchestrates candidate building, sub-extractors, and CertificationProfile generation.
"""

import os
import json
from typing import List, Dict, Any, Optional
from ...models.layout import LayoutDocument, TextBlock
from ...models.section import ResumeSection
from ...models.skills import SkillsIntelligence
from ...models.certification import CertificationIntelligence, CertificationEntry, CertificationProfile, CertificationCandidate
from .certification_candidate_builder import CertificationCandidateBuilder
from .certification_detail_extractor import (
    CertificationNameExtractor,
    CertificationProviderExtractor,
    CertificationDateExtractor,
    CertificationIdExtractor,
    CertificationUrlExtractor,
    CertificationSkillMapper,
    CertificationCategoryClassifier,
)
from ...utils.logger import setup_logger

logger = setup_logger("RPI.CertificationExtractor")

RESOURCES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "resources"))

class CertificationExtractor:
    """Orchestrates Phase 5.6 Certification Intelligence Engine."""

    def __init__(self) -> None:
        self.candidate_builder = CertificationCandidateBuilder()
        self.name_extractor = CertificationNameExtractor()
        self.date_extractor = CertificationDateExtractor()
        self.id_extractor = CertificationIdExtractor()
        self.url_extractor = CertificationUrlExtractor()
        self.skill_mapper = CertificationSkillMapper()

        providers = self._load_json("certification_providers.json")
        categories = self._load_json("certification_categories.json")

        self.provider_extractor = CertificationProviderExtractor(providers)
        self.category_classifier = CertificationCategoryClassifier(categories)

    def _load_json(self, filename: str) -> Any:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource {filename}: {str(e)}")
        return {}

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection], skills_intel: Optional[SkillsIntelligence] = None) -> CertificationIntelligence:
        logger.info(f"CertificationExtractor processing certifications for: {layout_doc.file_path}")

        cert_sec_ids = [s.section_id for s in sections if s.section_type in ("CERTIFICATIONS", "LICENSES")]
        target_blocks: List[TextBlock] = []

        for page in layout_doc.pages:
            for b in page.blocks:
                if any(b.block_id in s.block_ids for s in sections if s.section_id in cert_sec_ids):
                    target_blocks.append(b)

        if not target_blocks:
            return CertificationIntelligence()

        candidates: List[CertificationCandidate] = self.candidate_builder.split_into_candidates(target_blocks, "CERTIFICATIONS")
        entries: List[CertificationEntry] = []

        for idx, cand in enumerate(candidates, start=1):
            c_text = cand.raw_text

            c_name = self.name_extractor.extract_name(c_text, idx)
            c_provider = self.provider_extractor.extract_provider(c_text, idx)
            c_issue, c_expiry, never_exp = self.date_extractor.extract_dates(c_text, idx)
            c_cred_id = self.id_extractor.extract_id(c_text, idx)
            c_url = self.url_extractor.extract_url(c_text, idx)
            c_skills = self.skill_mapper.map_skills(c_text, skills_intel)
            c_category = self.category_classifier.classify_category(c_text, idx)

            status = "Active" if (never_exp or not c_expiry) else "Expired"

            entry = CertificationEntry(
                certification_id=f"cert_entry_{idx:03d}",
                certification_name=c_name,
                normalized_name=c_name.normalized_value if c_name else f"Certification #{idx}",
                issuing_organization=c_provider,
                certification_category=c_category,
                credential_id=c_cred_id,
                issue_date=c_issue,
                expiry_date=c_expiry,
                never_expires=never_exp,
                verification_url=c_url,
                skills=c_skills,
                verification_status=status,
                confidence=cand.confidence,
            )
            entries.append(entry)

        # Profile Metrics
        prov_list = list(dict.fromkeys([e.issuing_organization.value for e in entries if e.issuing_organization]))
        cat_list = list(dict.fromkeys([e.certification_category.value for e in entries if e.certification_category]))

        active_count = sum(1 for e in entries if e.verification_status == "Active")
        expired_count = sum(1 for e in entries if e.verification_status == "Expired")
        cloud_count = sum(1 for e in entries if e.certification_category and e.certification_category.value == "Cloud")
        ai_count = sum(1 for e in entries if e.certification_category and e.certification_category.value in ("Artificial Intelligence", "Machine Learning"))

        most_common = prov_list[0] if prov_list else None

        profile = CertificationProfile(
            total_certifications=len(entries),
            active_certifications=active_count,
            expired_certifications=expired_count,
            cloud_certifications=cloud_count,
            ai_certifications=ai_count,
            providers=prov_list,
            certification_categories=cat_list,
            most_common_provider=most_common,
        )

        avg_conf = (sum(e.confidence for e in entries) / len(entries)) if entries else 1.0

        return CertificationIntelligence(
            certifications=entries,
            certification_profile=profile,
            overall_confidence=round(avg_conf, 2),
        )
