# rewrite_strategy.py
from typing import Dict, List, Optional
from pydantic import BaseModel

class SectionStrategy(BaseModel):
    section_name: str
    priority: str                       # "CRITICAL" | "HIGH" | "MEDIUM" | "PASS_THROUGH"
    focus_action: str                   # "REPHRASE_KEYWORDS" | "STRENGTHEN_VERBS" | "FORMAT_STANDARD" | "LEAVE_AS_IS"
    signals_applied: List[str]          # Signal keywords or details mapped to this section
    quantification_instruction: str     # Preserving rules for metrics
    rephrase_ontology_mappings: Dict[str, str] = {}  # Target keyword -> Instruction category rephrasing

class RewriteStrategyModel(BaseModel):
    strategy_id: str
    target_score_goal: int = 90
    global_rules: List[str] = []
    section_strategies: List[SectionStrategy] = []
    structural_fixes_required: List[str] = []

class RewriteStrategist:
    """
    Analyzes optimization signals and maps them to clean section-by-section strategies.
    Ensures that writing priorities are clear before the prompts are compiled.
    """
    def __init__(self, resume_text: str, job_description: str, optimization_signals: List[dict]):
        self.resume_text = resume_text
        self.job_description = job_description
        self.signals = optimization_signals

    def build_strategy(self) -> RewriteStrategyModel:
        # Determine global rules
        global_rules = [
            "Never invent any metric, percentage, dollar amount, or timeframe.",
            "Never invent a skill, tool, or technology that has no evidence in the source resume.",
            "Never swap or alter past job titles, company names, or dates."
        ]

        # Extract structural fixes
        struct_fixes = [
            s.get("instruction", "")
            for s in self.signals
            if s.get("type") == "STRUCTURAL_FIX" and s.get("instruction")
        ]

        # Group signals for different sections
        summary_skills_sigs = []
        exp_sigs = []
        edu_proj_sigs = []

        for sig in self.signals:
            sig_type = sig.get("type", "")
            kw = sig.get("target_keyword", "")
            if not kw:
                continue

            if sig_type in ("TITLE_ALIGNMENT", "SUMMARY_ENRICHMENT"):
                summary_skills_sigs.append(kw)
            elif sig_type == "REPHRASE":
                summary_skills_sigs.append(kw)
                exp_sigs.append(kw)
            elif sig_type == "STRENGTHEN_BULLET":
                exp_sigs.append(kw)
                edu_proj_sigs.append(kw)
            elif sig_type == "GAP_FLAG":
                # GAP_FLAGS are excluded globally from all strategies
                pass

        # Build Section Strategies
        strategies = [
            SectionStrategy(
                section_name="summary_skills",
                priority="HIGH" if summary_skills_sigs else "MEDIUM",
                focus_action="REPHRASE_KEYWORDS" if summary_skills_sigs else "FORMAT_STANDARD",
                signals_applied=summary_skills_sigs,
                quantification_instruction="Derive professional summary claims strictly from existing experience bullets.",
                rephrase_ontology_mappings={
                    s.get("target_keyword"): s.get("instruction")
                    for s in self.signals
                    if s.get("type") == "REPHRASE" and s.get("target_keyword")
                }
            ),
            SectionStrategy(
                section_name="experience",
                priority="CRITICAL",
                focus_action="STRENGTHEN_VERBS",
                signals_applied=exp_sigs,
                quantification_instruction="Never estimate or invent metrics. Only keep existing numbers from original bullets.",
                rephrase_ontology_mappings={
                    s.get("target_keyword"): s.get("instruction")
                    for s in self.signals
                    if s.get("type") == "REPHRASE" and s.get("target_keyword")
                }
            ),
            SectionStrategy(
                section_name="edu_projects",
                priority="MEDIUM",
                focus_action="FORMAT_STANDARD",
                signals_applied=edu_proj_sigs,
                quantification_instruction="Mostly pass-through. Apply structural corrections to dates."
            )
        ]

        return RewriteStrategyModel(
            strategy_id="strategy_v2_1",
            target_score_goal=90,
            global_rules=global_rules,
            section_strategies=strategies,
            structural_fixes_required=struct_fixes
        )
