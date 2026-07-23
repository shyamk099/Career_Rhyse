"""
RPI Engine Pipeline Orchestrator for Phase 6 (Canonical Resume Engine Integration).
"""

import os
import json
import time
from typing import Dict, Any, List, Tuple
from dataclasses import is_dataclass, asdict
from .utils.logger import setup_logger
from .utils.decorators import time_stage
from .utils.validators import FileValidator
from .utils.file_detector import FileDetector
from .extractors.document_loader import DocumentLoader
from .analyzers.layout_analyzer import LayoutAnalyzer
from .analyzers.section_detector import SectionDetector
from .extractors.entity_extractor import EntityExtractor
from .models.document import TextDocument
from .models.layout import LayoutDocument
from .models.section import ResumeSection
from .models.contact import ContactIntelligence
from .models.experience import ExperienceIntelligence
from .models.education import EducationIntelligence
from .models.skills import SkillsIntelligence
from .models.project import ProjectIntelligence
from .models.certification import CertificationIntelligence
from .models.awards import AwardsIntelligence
from .models.languages import LanguageIntelligence
from .models.resume_document import ResumeDocument
from .models.metadata import ResumeMetadata
from .canonical.canonical_engine import CanonicalEngine

logger = setup_logger("RPI.Pipeline")

OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "output", "rpi"))
PHASES_DIR = os.path.join(OUTPUT_DIR, "phases")

class Pipeline:
    """
    Orchestrates RPI Engine pipeline across Phase 2, Phase 3, Phase 3.5, Phase 4, Phase 5.1 through Phase 5.7, and Phase 6.
    Maintains single master ResumeDocument and exports consolidated phase JSONs & final_resume.json.
    """

    def __init__(self) -> None:
        self.document_loader = DocumentLoader()
        self.layout_analyzer = LayoutAnalyzer()
        self.section_detector = SectionDetector()
        self.entity_extractor = EntityExtractor()
        self.canonical_engine = CanonicalEngine()

    def run(self, file_path: str) -> ResumeDocument:
        """Executes full pipeline through Phase 6 Canonical Resume Engine and updates master final_resume.json."""
        logger.info(f"Starting RPI Pipeline execution for: {file_path}")
        start_time = time.perf_counter()

        os.makedirs(PHASES_DIR, exist_ok=True)

        # Stage 1: Validate File
        self._stage_validate_file(file_path)

        # Stage 2: Document Loading & Text Extraction (Phase 2)
        text_document = self._stage_document_loading(file_path)
        self._save_phase_output("phase_02.json", text_document)

        # Stage 3 & 3.5: Layout Analysis & Normalization (Phase 3 & 3.5)
        layout_document = self._stage_layout_analysis(text_document)
        self._save_phase_output("phase_03.json", layout_document.to_dict())
        self._save_phase_output("phase_035.json", layout_document.to_dict())

        # Stage 4: Section Detection (Phase 4)
        sections = self._stage_section_detection(layout_document)

        # Stage 5: Entity Extraction (Phase 5.1 Contact through Phase 5.7 Awards & Languages)
        contact_intelligence, experience_intelligence, education_intelligence, skills_intelligence, project_intelligence, certification_intelligence, awards_intelligence, language_intelligence = self._stage_entity_extraction(layout_document, sections)

        # Build / Enrich Master ResumeDocument
        file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        ext = FileDetector.get_extension(file_path).lstrip(".")

        metadata = ResumeMetadata(
            generated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            input_file_name=os.path.basename(file_path),
            input_file_type=ext,
            input_file_size=file_size,
        )

        master_resume_doc = ResumeDocument(
            metadata=metadata,
            document_loading={
                "file_path": file_path,
                "file_type": ext,
                "page_count": text_document.page_count,
                "word_count": text_document.word_count,
                "character_count": text_document.character_count,
            },
            layout_document=layout_document.to_dict(),
            sections=sections,
            contact_intelligence=contact_intelligence,
            experience_intelligence=experience_intelligence,
            education_intelligence=education_intelligence,
            skills_intelligence=skills_intelligence,
            project_intelligence=project_intelligence,
            certification_intelligence=certification_intelligence,
            awards_intelligence=awards_intelligence,
            language_intelligence=language_intelligence,
        )

        # Stage 6: Canonical Resume Engine (Phase 6)
        canonical_resume = self._stage_canonical_engine(master_resume_doc)
        master_resume_doc.canonical_resume = canonical_resume

        # Update Master final_resume.json
        self._save_master_final_resume(master_resume_doc)

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.info(f"Pipeline Completed Through Phase 6 | Sections: {len(sections)} | Score: {canonical_resume.resume_score.overall_score if canonical_resume.resume_score else 'N/A'} | Seniority: {canonical_resume.career_profile.seniority_level if canonical_resume.career_profile else 'N/A'} | Total Time: {elapsed_ms:.2f} ms")

        return master_resume_doc

    @time_stage("1. Validate File")
    def _stage_validate_file(self, file_path: str) -> None:
        FileValidator.validate_file(file_path)

    @time_stage("2. Document Loading (Phase 2)")
    def _stage_document_loading(self, file_path: str) -> TextDocument:
        return self.document_loader.load_document(file_path)

    @time_stage("3. Layout Analysis & Normalization (Phase 3 & 3.5)")
    def _stage_layout_analysis(self, text_document: TextDocument) -> LayoutDocument:
        return self.layout_analyzer.analyze(text_document)

    @time_stage("4. Intelligent Section Detection (Phase 4)")
    def _stage_section_detection(self, layout_document: LayoutDocument) -> List[ResumeSection]:
        return self.section_detector.analyze(layout_document)

    @time_stage("5. Entity Extraction (Phase 5.1 Contact through Phase 5.7 Awards & Languages)")
    def _stage_entity_extraction(self, layout_document: LayoutDocument, sections: List[ResumeSection]) -> Tuple[ContactIntelligence, ExperienceIntelligence, EducationIntelligence, SkillsIntelligence, ProjectIntelligence, CertificationIntelligence, AwardsIntelligence, LanguageIntelligence]:
        return self.entity_extractor.extract(layout_document, sections)

    @time_stage("6. Canonical Resume Engine (Phase 6)")
    def _stage_canonical_engine(self, resume_doc: ResumeDocument):
        return self.canonical_engine.build(resume_doc)

    def _save_phase_output(self, filename: str, content: Any) -> None:
        try:
            path = os.path.join(PHASES_DIR, filename)
            if hasattr(content, "to_dict"):
                out_data = content.to_dict()
            elif is_dataclass(content):
                out_data = asdict(content)
            else:
                out_data = content

            with open(path, "w", encoding="utf-8") as f:
                json.dump(out_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved phase output: {path}")
        except Exception as e:
            logger.warning(f"Failed to save phase output {filename}: {str(e)}")

    def _save_master_final_resume(self, master_doc: ResumeDocument) -> None:
        try:
            path = os.path.join(OUTPUT_DIR, "final_resume.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(master_doc.to_dict(), f, indent=2, ensure_ascii=False)
            logger.info(f"Successfully updated master final_resume.json: {path}")
        except Exception as e:
            logger.warning(f"Failed to update final_resume.json: {str(e)}")
