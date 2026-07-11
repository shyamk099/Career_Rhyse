# prompt_builder.py
from typing import List
from services.optimizer.rewrite_strategy import RewriteStrategyModel, SectionStrategy

class PromptBuilder:
    """
    Dynamically generates clean, structured LLM user prompts for specific resume sections
    using the determined strategic choices and mapped optimization signals.
    """
    def __init__(self, strategy: RewriteStrategyModel, original_resume: str, job_description: str):
        self.strategy = strategy
        self.original_resume = original_resume
        self.job_description = job_description

    def _build_signals_block(self, strategy: SectionStrategy, all_signals: List[dict]) -> str:
        lines = []
        # Filter signals relevant to this section's strategy
        section_types = []
        if strategy.section_name == "summary_skills":
            section_types = ["REPHRASE", "GAP_FLAG", "TITLE_ALIGNMENT", "SUMMARY_ENRICHMENT"]
        elif strategy.section_name == "experience":
            section_types = ["REPHRASE", "GAP_FLAG", "STRENGTHEN_BULLET"]
        elif strategy.section_name == "edu_projects":
            section_types = ["STRUCTURAL_FIX", "STRENGTHEN_BULLET"]

        filtered_sigs = [s for s in all_signals if s.get("type") in section_types]
        
        for idx, sig in enumerate(filtered_sigs, 1):
            stype = sig.get("type", "")
            kw = sig.get("target_keyword", "")
            instr = sig.get("instruction", "")
            if stype == "GAP_FLAG":
                lines.append(f"  {idx}. ⛔ GAP_FLAG [{kw}]: {instr} -> Do NOT write or add this keyword anywhere.")
            elif stype == "REPHRASE":
                lines.append(f"  {idx}. ✅ REPHRASE [{kw}]: {instr} -> Rule: Category label framing only. Do not claim direct tools experience if you only have adjacent tools.")
            else:
                lines.append(f"  {idx}. {stype}: {instr}")
        return "\n".join(lines) if lines else "  No specific signals - keep overall formatting consistent and clean."

    def build_section_prompt(self, strategy: SectionStrategy, all_signals: List[dict], template: str) -> str:
        signals_text = self._build_signals_block(strategy, all_signals)
        
        # Inject the parsed parameters directly into the target template
        return template.format(
            signals_text=signals_text,
            resume_text=self.original_resume[:2000],
            job_description=self.job_description[:1000]
        )
