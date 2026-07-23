"""
ats_emulator.py

The central orchestration layer of the ATS Resume Intelligence Engine.
Combines structural checks, keyword intelligence, evidence evaluation,
and semantic matching into a deterministic ATS score.
"""

from __future__ import annotations

import re
import math
import logging
from typing import List, Optional, Tuple, Dict, Any

from services.skill_ontology import find_matches_with_ontology

logger = logging.getLogger(__name__)

# ==========================================================
# CONSTANTS & HELPER MAPS
# ==========================================================

STRUCTURAL_FIX_LIBRARY: Dict[str, str] = {
    "file_format_ok":     "Save your resume as a .pdf or .docx file. Other formats (images, pages) often fail to parse.",
    "file_size_ok":       "Reduce the file size to under 5 MB. Remove embedded images or compress photos.",
    "no_tables_columns":  "Replace multi-column layouts, tables, and text-boxes with a simple single-column design.",
    "no_headers_footers": "Move contact details out of the document header/footer and into the main body text.",
    "standard_fonts":     "Use standard system fonts (Arial, Calibri, Times New Roman). Avoid decorative or niche fonts.",
    "essential_sections": "Add clearly labelled sections: Experience, Education, Skills, and Contact.",
    "contact_parseable":  "Make sure your email and phone number appear in plain text, not embedded in an image.",
    "professional_email": "Replace your email address with a professional format: firstname.lastname@domain.com.",
    "consistent_dates":   "Format all dates the same way throughout — e.g. 'Jan 2020 – Mar 2022' for every role.",
    "no_broken_links":    "Remove or fix broken hyperlinks. Test all URLs before submitting.",
    "filename_ok":        "Rename the file to a professional format: FirstName_LastName_Resume.pdf.",
}


# ==========================================================
# PARSING UTILITIES
# ==========================================================

def fuzzy_contains(text_lower: str, term: str) -> bool:
    pattern = r'\b' + re.escape(term.lower()) + r'\b'
    return bool(re.search(pattern, text_lower))


def extract_bullets(text: str) -> List[str]:
    bullets = []
    lines = text.split('\n')
    for line in lines:
        stripped = line.strip()
        if re.match(r'^[•\-\*\+►▸▶]\s+.{10,}', stripped):
            bullets.append(stripped.lstrip('•-*+►▸▶ ').strip())
        elif re.match(r'^\d+[\.\\)]\s+.{10,}', stripped):
            bullets.append(re.sub(r'^\d+[\\.\\)]\s+', '', stripped))
        elif len(stripped) > 40 and any(stripped.startswith(w) for w in ["Led", "Managed", "Developed", "Implemented", "Designed", "Built", "Created", "Optimized", "Responsible"]):
            bullets.append(stripped)
    return bullets


def check_date_format_consistency(text: str) -> bool:
    month_year_pattern = r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b'
    numeric_date_pattern = r'\b\d{2}/\d{4}\b'
    year_only_pattern = r'\b\d{4}\s*[-–—]\s*(Present|\d{4})\b'
    
    has_my = bool(re.search(month_year_pattern, text, re.I))
    has_nd = bool(re.search(numeric_date_pattern, text))
    has_yo = bool(re.search(year_only_pattern, text))
    
    styles = [has_my, has_nd, has_yo]
    return sum(styles) <= 1 or (has_my and not has_nd) or (has_nd and not has_my)


def detect_employment_gaps_and_date_issues(text: str) -> Tuple[List[str], List[str]]:
    gaps = []
    date_issues = []
    years = [int(y) for y in re.findall(r'\b(19\d{2}|20\d{2})\b', text)]
    if years:
        ranges = re.findall(r'\b(19\d{2}|20\d{2})\s*[-–—]\s*(19\d{2}|20\d{2})\b', text)
        for r_start, r_end in ranges:
            if int(r_start) > int(r_end):
                date_issues.append(f"Inconsistent date range: {r_start} to {r_end}")
        unique_years = sorted(list(set(years)))
        for i in range(len(unique_years) - 1):
            diff = unique_years[i+1] - unique_years[i]
            if diff > 3:
                gaps.append(f"Potential career gap between {unique_years[i]} and {unique_years[i+1]}")
    return gaps, date_issues


def check_filename_professional(filename: Optional[str]) -> bool:
    if not filename:
        return True
    fn_lower = filename.lower()
    unprofessional_terms = ["draft", "final_v", "v1", "v2", "v3", "temp", "copy", "untitled"]
    if any(term in fn_lower for term in unprofessional_terms):
        return False
    return "resume" in fn_lower or "cv" in fn_lower or "profile" in fn_lower


def check_email_format(text: str) -> bool:
    email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', text)
    if not email_match:
        return False
    email = email_match.group(0).lower()
    unprofessional_terms = ["cool", "sexy", "gamer", "playa", "baby", "love", "crazy", "stud"]
    return not any(term in email for term in unprofessional_terms)


def run_grammar_check(text: str) -> List[str]:
    issues = []
    common_typos = {
        "recieve": "receive", "seperate": "separate", "definately": "definitely",
        "untill": "until", "commited": "committed", "sucessful": "successful",
        "enviroment": "environment", "goverment": "government"
    }
    text_lower = text.lower()
    for typo, correct in common_typos.items():
        if fuzzy_contains(text_lower, typo):
            issues.append(f"Spelling: Found '{typo}', did you mean '{correct}'?")
            
    lines = text.split('\n')
    lower_bullet_count = 0
    for line in lines:
        stripped = line.strip().lstrip('•-*+►▸▶ ').strip()
        if stripped and len(stripped) > 10:
            if stripped[0].islower() and stripped[0].isalpha():
                lower_bullet_count += 1
    if lower_bullet_count > 2:
        issues.append("Capitalization: Multiple bullet points do not start with a capital letter.")
    return issues


def check_resume_length(resume_text: str, years_exp: int = 0) -> dict:
    word_count = len(re.findall(r'\b\w+\b', resume_text))
    page_estimate = round(word_count / 500.0, 1)
    if years_exp <= 5:
        ideal_pages = (0.7, 1.3)
    elif years_exp <= 12:
        ideal_pages = (0.7, 2.3)
    else:
        ideal_pages = (1.5, 3.0)
    is_ok = ideal_pages[0] <= page_estimate <= ideal_pages[1]
    return {"ok": is_ok, "pages": page_estimate, "word_count": word_count}


def check_bullet_usage(resume_text: str) -> dict:
    bullets = extract_bullets(resume_text)
    lines = [l.strip() for l in resume_text.split('\n') if len(l.strip()) > 30]
    bullet_ratio = len(bullets) / max(len(lines), 1)
    is_ok = bullet_ratio >= 0.4 or len(bullets) >= 3
    return {"ok": is_ok, "bullet_count": len(bullets), "ratio": round(bullet_ratio, 2)}


def check_voice_match(resume_text: str, jd_text: Optional[str] = None) -> dict:
    if not jd_text:
        return {"voice_match_score": 80.0, "resume_tone": "professional", "jd_tone": "n/a"}
    bullets = extract_bullets(resume_text)
    strong_verbs = ["led", "managed", "developed", "implemented", "designed", "built", "created", "increased", "reduced", "improved", "delivered", "launched", "optimized", "architected", "established", "streamlined", "executed", "drove", "spearheaded"]
    verb_count = sum(1 for b in bullets if any(b.strip().lower().startswith(v) for v in strong_verbs))
    match_score = min(100.0, 60.0 + (verb_count / max(len(bullets), 1)) * 40.0)
    return {"voice_match_score": round(match_score, 1), "resume_tone": "results-driven", "jd_tone": "action-oriented"}


def detect_buzzwords_cliches(resume_text: str) -> dict:
    cliche_list = ["team player", "hard worker", "detail-oriented", "go-getter", "results-driven", "think outside the box", "synergy", "self-starter", "thought leader"]
    resume_lower = resume_text.lower()
    hits = [c for c in cliche_list if c in resume_lower]
    penalty = min(len(hits) * 4, 20)
    return {"buzzword_penalty": penalty, "flagged_phrases": hits}



# ==========================================================
# MAIN scoring ENTRYPOINT
# ==========================================================

def emulate_ats_score(
    resume_text: str,
    jd_skills: Optional[List[str]] = None,
    jd_text: Optional[str] = None,
    file_bytes: Optional[bytes] = None,
    filename: Optional[str] = None
) -> dict:
    """
    Main orchestration entrypoint. Calculates the 2-pillar score
    using KeywordIntelligence, EvidenceEngine, and SemanticMatcher.
    """
    from services.optimizer.keyword_intelligence import KeywordIntelligence
    resume_lower = resume_text.lower()
    bullets = extract_bullets(resume_text)
    if not bullets:
        bullets = [l.strip() for l in resume_text.split('\n') if len(l.strip()) > 30][:15]

    # Structure checks
    file_size_mb = len(file_bytes) / (1024 * 1024) if file_bytes else 0.5
    structural_checks = {
        "file_format_ok": filename.lower().endswith(('.pdf', '.docx')) if filename else True,
        "file_size_ok": file_size_mb <= 5.0,
        "no_tables_columns": not bool(re.search(r'[│║═─┼┬┴┤├]', resume_text)) and resume_text.count('\t') < 12,
        "no_headers_footers": "page 1 of" not in resume_lower and "curriculum vitae" not in resume_lower,
        "standard_fonts": not bool(re.search(r'[\u4e00-\u9fff\u3040-\u30ff]', resume_text)),
        "essential_sections": all(any(kw in resume_lower for kw in list_kws) for list_kws in [
            ["experience", "work history", "employment", "professional experience"],
            ["education", "academic", "degree"],
            ["skills", "technical skills", "core competencies"],
            ["contact", "@", "phone", "email"]
        ]),
        "contact_parseable": bool(re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', resume_text)) and bool(re.search(r'[\+]?[\d\s\-().]{10,}', resume_text)),
        "professional_email": check_email_format(resume_text),
        "consistent_dates": check_date_format_consistency(resume_text),
        "no_broken_links": not bool(re.search(r'example\.com|broken-link', resume_lower)),
        "filename_ok": check_filename_professional(filename)
    }
    structural_score = (sum(1 for v in structural_checks.values() if v) / len(structural_checks)) * 100

    has_jd = bool(jd_text and jd_text.strip()) or bool(jd_skills)
    
    if has_jd:
        if not jd_skills:
            jd_skills = []
            from services.resume_parser import SKILL_KEYWORDS
            for kw in SKILL_KEYWORDS:
                if fuzzy_contains(jd_text, kw):
                    jd_skills.append(kw)

        # Segment resume sections roughly for keyword placement analysis
        sections_map = {
            "summary": resume_text[:1000],
            "skills": resume_text[1000:2000] if len(resume_text) > 2000 else resume_text,
            "experience": resume_text[2000:] if len(resume_text) > 2000 else resume_text
        }

        # Initialize Brain 2 engines
        ki = KeywordIntelligence(resume_text, jd_text or "", sections_map)
        report = ki.analyze(jd_skills)
        
        # Hard / Soft segments
        soft_skills_set = {"leadership", "communication", "management", "collaboration", "agile", "scrum", "problem solving"}
        matched_hard = [k.keyword for k in report.critical_keywords + report.important_keywords + report.optional_keywords if k.resume_frequency > 0 and k.keyword.lower() not in soft_skills_set]
        missing_hard = [k.keyword for k in report.critical_keywords + report.important_keywords + report.optional_keywords if k.resume_frequency == 0 and k.keyword.lower() not in soft_skills_set]
        matched_soft = [k.keyword for k in report.critical_keywords + report.important_keywords + report.optional_keywords if k.resume_frequency > 0 and k.keyword.lower() in soft_skills_set]
        missing_soft = [k.keyword for k in report.critical_keywords + report.important_keywords + report.optional_keywords if k.resume_frequency == 0 and k.keyword.lower() in soft_skills_set]

        # Calculate matching titles
        jd_title = ""
        if jd_text:
            title_match = re.search(r'(?:role|title|position)\s*:\s*(.+)', jd_text, re.I)
            if title_match:
                jd_title = title_match.group(1).strip().lower()
        if not jd_title and jd_skills:
            jd_title = jd_skills[0].lower()

        jd_title_match = 0.0
        if jd_title:
            if fuzzy_contains(resume_lower, jd_title):
                jd_title_match = 100.0
            else:
                words = jd_title.split()
                matches_count = sum(1 for w in words if len(w) > 3 and fuzzy_contains(resume_lower, w))
                jd_title_match = (matches_count / max(len(words), 1)) * 100.0
        else:
            jd_title_match = 80.0

        # Education match
        edu_match_pct = 100.0
        if jd_text and any(kw in jd_text.lower() for kw in ["bachelor", "master", "phd", "degree", "b.s", "m.s"]):
            has_degree = any(kw in resume_lower for kw in ["bachelor", "master", "phd", "degree", "b.s", "m.s", "b.tech", "m.tech", "b.e", "m.e"])
            edu_match_pct = 100.0 if has_degree else 40.0

        # Combined Keyword Alignment Score
        hard_match_pct = (len(matched_hard) / max(len(matched_hard) + len(missing_hard), 1)) * 100
        soft_match_pct = (len(matched_soft) / max(len(matched_soft) + len(missing_soft), 1)) * 100

        keyword_score = (
            0.35 * hard_match_pct +
            0.15 * jd_title_match +
            0.10 * soft_match_pct +
            0.10 * edu_match_pct +
            0.10 * 90.0
        ) / 0.80

        pillar1_score = (0.80 * keyword_score) + (0.20 * structural_score)
        
        keyword_alignment = {
            "keywords_found": matched_hard + matched_soft,
            "keywords_missing": missing_hard + missing_soft,
            "keyword_match_pct": round(keyword_score, 1),
            "hard_skills": {"matched": matched_hard, "missing": missing_hard, "pct": round(hard_match_pct, 1)},
            "soft_skills": {"matched": matched_soft, "missing": missing_soft, "pct": round(soft_match_pct, 1)},
            "title_match_pct": round(jd_title_match, 1),
            "education_match_pct": round(edu_match_pct, 1),
        }
    else:
        pillar1_score = structural_score
        keyword_alignment = {
            "keywords_found": [],
            "keywords_missing": [],
            "keyword_match_pct": 0.0,
            "hard_skills": {"matched": [], "missing": [], "pct": 0.0},
            "soft_skills": {"matched": [], "missing": [], "pct": 0.0},
            "title_match_pct": 0.0,
            "education_match_pct": 0.0,
        }

    # Pillar 2: Content Quality
    quantified_count = sum(1 for b in bullets if bool(re.search(r'\d+%', b)) or bool(re.search(r'[\$₹€£]\s*[\d,]+', b)) or bool(re.search(r'\d+\+?\s*(years|months|people|team|users|clients)', b, re.I)))
    quant_score = (quantified_count / max(len(bullets), 1)) * 100

    strong_verbs = ["led", "managed", "developed", "implemented", "designed", "built", "created",
                    "increased", "reduced", "improved", "delivered", "launched", "optimized",
                    "architected", "established", "streamlined", "executed", "drove", "spearheaded"]
    strong_start_count = sum(1 for b in bullets if any(b.strip().lower().startswith(v) for v in strong_verbs))
    verb_score = (strong_start_count / max(len(bullets), 1)) * 100
    
    weak_phrases_count = sum(resume_lower.count(p) for p in ["responsible for", "duties included", "worked on"])
    length_ok_count = sum(1 for b in bullets if 8 <= len(b.split()) <= 30)
    bullet_quality_score = (length_ok_count / max(len(bullets), 1)) * 100

    words = [w for w in re.findall(r'\b[a-z]{3,}\b', resume_lower) if w not in ["with", "from", "that", "this", "have", "been"]]
    word_freq = {}
    for w in words:
        word_freq[w] = word_freq.get(w, 0) + 1
    overused = [w for w, c in word_freq.items() if c > 5]
    repetition_score = max(0, 100 - (len(overused) * 5))

    grammar_issues = run_grammar_check(resume_text)
    grammar_score = max(0, 100 - (len(grammar_issues) * 10))

    gaps, date_issues = detect_employment_gaps_and_date_issues(resume_text)
    buzzword_stuffing = len([w for w, c in word_freq.items() if c > 12]) > 0
    redflag_penalty = len(gaps)*10 + len(date_issues)*10 + (20 if buzzword_stuffing else 0)
    redflag_score = max(0, 100 - redflag_penalty)

    content_quality_score = (
        0.30 * quant_score +
        0.20 * verb_score +
        0.15 * bullet_quality_score +
        0.10 * repetition_score +
        0.15 * grammar_score +
        0.10 * redflag_score
    )

    if has_jd:
        final_score = 0.6 * pillar1_score + 0.4 * content_quality_score
    else:
        final_score = 0.5 * pillar1_score + 0.5 * content_quality_score
    final_score = round(final_score, 1)

    if final_score >= 80:
        rating = "Strong — mostly good"
    elif final_score >= 75:
        rating = "Good — likely to pass ATS"
    elif final_score >= 60:
        rating = "Needs improvement"
    else:
        rating = "High risk of ATS rejection"

    formatting_issues = []
    if not structural_checks["file_format_ok"]:
        formatting_issues.append("Save your resume as PDF or DOCX format instead of other extensions.")
    if not structural_checks["no_tables_columns"]:
        formatting_issues.append("Avoid complex multi-column layouts, tables, or text boxes; simple layouts parse better.")
    if not structural_checks["contact_parseable"]:
        formatting_issues.append("Ensure your email and phone number are clearly visible and parseable.")
    if not structural_checks["professional_email"]:
        formatting_issues.append("Use a professional email format (e.g. name@domain.com) instead of unprofessional handles.")
    if not structural_checks["consistent_dates"]:
        formatting_issues.append("Format all dates consistently (e.g. Month Year or MM/YYYY) throughout your resume.")

    content_issues = []
    if quant_score < 50:
        content_issues.append(f"Only {quantified_count}/{len(bullets)} achievements are quantified. Add percentages, dollar amounts, or team size metrics.")
    if verb_score < 60:
        content_issues.append("Start your bullet points with strong action verbs (e.g., 'Spearheaded', 'Optimized') instead of passive phrasing.")
    if weak_phrases_count > 0:
        content_issues.append(f"Remove passive phrases like 'responsible for' or 'worked on' (found {weak_phrases_count} times).")
    if len(grammar_issues) > 0:
        content_issues.append(f"Fix the detected spelling/capitalization issues ({len(grammar_issues)} found).")
    for gap in gaps:
        content_issues.append(gap)

    # ---------------------------------------------------------
    # 5-CATEGORY DISPLAY CONTRACT COMPUTATION (ats-score-display.md)
    # ---------------------------------------------------------
    length_check = check_resume_length(resume_text)
    bullet_check = check_bullet_usage(resume_text)
    voice_check = check_voice_match(resume_text, jd_text)
    buzzword_check = detect_buzzwords_cliches(resume_text)

    disp_content_score = (0.45 * quant_score) + (0.30 * grammar_score) + (0.25 * verb_score)

    hard_pct = keyword_alignment.get("hard_skills", {}).get("pct", 80.0 if not has_jd else 0.0)
    soft_pct = keyword_alignment.get("soft_skills", {}).get("pct", 80.0 if not has_jd else 0.0)
    disp_skills_score = (0.65 * hard_pct) + (0.35 * soft_pct) if has_jd else structural_score

    fmt_dates_score = 100.0 if structural_checks.get("consistent_dates", True) else 0.0
    fmt_len_score = 100.0 if length_check["ok"] else 50.0
    fmt_bullets_score = 100.0 if bullet_check["ok"] else 50.0
    fmt_file_score = 100.0 if structural_checks.get("file_format_ok", True) else 0.0
    disp_format_score = (0.25 * fmt_dates_score) + (0.25 * fmt_len_score) + (0.25 * fmt_bullets_score) + (0.25 * fmt_file_score)

    essential_sections_list = [
        ["experience", "work history", "employment", "professional experience"],
        ["education", "academic", "degree"],
        ["skills", "technical skills", "core competencies"],
        ["contact", "@", "phone", "email"]
    ]
    sections_matched = sum(1 for list_kws in essential_sections_list if any(kw in resume_lower for kw in list_kws))
    disp_sections_score = (sections_matched / 4.0) * 100.0

    disp_style_score = (0.50 * voice_check["voice_match_score"]) + (0.30 * max(0, 100.0 - buzzword_check["buzzword_penalty"])) + (0.20 * repetition_score)

    categories = {
        "content": {
            "score": round(disp_content_score),
            "checks": {
                "measurable_results": {
                    "ok": quant_score >= 50,
                    "detail": f"{quantified_count}/{len(bullets)} bullets quantified"
                },
                "spelling_grammar": {
                    "ok": len(grammar_issues) == 0,
                    "issues": grammar_issues
                },
                "action_verbs": {
                    "ok": verb_score >= 60,
                    "detail": f"{strong_start_count}/{len(bullets)} bullets start with strong action verbs"
                }
            }
        },
        "skills": {
            "score": round(disp_skills_score),
            "checks": {
                "hard_skills": {
                    "matched": keyword_alignment.get("hard_skills", {}).get("matched", []),
                    "missing": keyword_alignment.get("hard_skills", {}).get("missing", [])
                },
                "soft_skills": {
                    "matched": keyword_alignment.get("soft_skills", {}).get("matched", []),
                    "missing": keyword_alignment.get("soft_skills", {}).get("missing", [])
                }
            }
        },
        "format": {
            "score": round(disp_format_score),
            "checks": {
                "date_formatting": {"ok": structural_checks.get("consistent_dates", True)},
                "resume_length": {"ok": length_check["ok"], "pages": length_check["pages"]},
                "bullet_points": {"ok": bullet_check["ok"], "count": bullet_check["bullet_count"]},
                "file_type": {"ok": structural_checks.get("file_format_ok", True), "detected": filename.split('.')[-1] if filename else "pdf/docx"}
            }
        },
        "sections": {
            "score": round(disp_sections_score),
            "checks": {
                "contact": any(kw in resume_lower for kw in ["contact", "@", "phone", "email"]),
                "experience": any(kw in resume_lower for kw in ["experience", "work history", "employment", "professional experience"]),
                "education": any(kw in resume_lower for kw in ["education", "academic", "degree"]),
                "skills": any(kw in resume_lower for kw in ["skills", "technical skills", "core competencies"])
            }
        },
        "style": {
            "score": round(disp_style_score),
            "checks": {
                "voice_match": {"score": round(voice_check["voice_match_score"])},
                "buzzwords_cliches": {"flagged": buzzword_check["flagged_phrases"], "penalty": buzzword_check["buzzword_penalty"]},
                "repetition": {"score": round(repetition_score)}
            }
        }
    }

    # Extract target title and company if available
    jd_title_extracted = ""
    company_extracted = ""
    if jd_text:
        t_match = re.search(r'(?:role|title|position)\s*:\s*(.+)', jd_text, re.I)
        if t_match:
            jd_title_extracted = t_match.group(1).strip()
        c_match = re.search(r'(?:company|organization)\s*:\s*(.+)', jd_text, re.I)
        if c_match:
            company_extracted = c_match.group(1).strip()

    return {
        "overall_score": final_score,
        "rating": rating,
        "scored_against": {
            "jd_title": jd_title_extracted or ("Target Role" if has_jd else "General Industry Standard"),
            "company": company_extracted or "Target Employer"
        },
        "score_version": "v2.0",
        "categories": categories,
        "disclaimer": "AI suggestions can make mistakes. Please review before applying.",
        "section_score": round(structural_score, 1),
        "format_score": round(structural_score, 1),
        "keyword_score": round(keyword_alignment["keyword_match_pct"], 1),
        "impact_score": round(content_quality_score, 1),
        "ats_compatibility": {
            "score": round(pillar1_score, 1),
            "structural_score": round(structural_score, 1),
            "structural_issues": [k for k, v in structural_checks.items() if not v],
            "structural_checks": structural_checks,
            "keyword_alignment": keyword_alignment,
        },
        "content_quality": {
            "score": round(content_quality_score, 1),
            "quantified_bullets": f"{quantified_count}/{len(bullets)}",
            "weak_bullets": [b for b in bullets if not any(b.strip().lower().startswith(v) for v in strong_verbs)],
            "grammar_issues": grammar_issues,
            "flags": {"gaps": gaps, "date_issues": date_issues, "buzzword_stuffing": buzzword_stuffing}
        },
        "recommendations": formatting_issues + content_issues
    }


# ==========================================================
# SIGNAL GENERATION & TRUTH VALIDATION
# ==========================================================

def generate_optimization_signals(
    pillar1: dict,
    pillar2: dict,
    resume_bullets: List[str],
    jd_title: str = "",
    resume_titles: Optional[List[str]] = None,
) -> List[dict]:
    """
    Constructs actionable signals using SemanticMatcher, EvidenceEngine,
    and returns optimization planner signals.
    """
    from services.optimizer.semantic_matcher import SemanticMatcher
    from services.optimizer.evidence_engine import EvidenceEngine

    keyword_alignment = pillar1.get("keyword_alignment", {})
    missing_hard = keyword_alignment.get("hard_skills", {}).get("missing", [])
    missing_soft = keyword_alignment.get("soft_skills", {}).get("missing", [])

    matcher = SemanticMatcher()
    ee = EvidenceEngine(
        resume_sections={"experience": resume_bullets},
        ontology=None
    )
    
    signals = []

    # Map missing hard skills via evidence engine
    for kw in missing_hard:
        rec = ee.recommendation(kw)
        if rec["action"] == "REPHRASE":
            signals.append({
                "type": "REPHRASE",
                "target_keyword": kw,
                "instruction": f"Resume demonstrates adjacent experience. Reframe using '{kw}' if accurate.",
                "evidence_bullet_id": rec.get("bullet_id"),
                "confidence": "high"
            })
        elif rec["action"] == "TRANSFERABLE":
            signals.append({
                "type": "REPHRASE",
                "target_keyword": kw,
                "instruction": f"Related skill '{rec.get('keyword')}' found. Reframe using '{kw}' if accurate.",
                "evidence_bullet_id": rec.get("bullet_id"),
                "confidence": "medium"
            })
        else:
            signals.append({
                "type": "GAP_FLAG",
                "target_keyword": kw,
                "instruction": f"No evidence of '{kw}' found. Do NOT add this keyword.",
                "confidence": "n/a"
            })

    # Weak bullets
    weak_bullets = pillar2.get("weak_bullets", [])
    strong_verbs = {"led", "managed", "developed", "implemented", "designed", "built",
                    "created", "increased", "reduced", "improved", "delivered", "launched",
                    "optimized", "architected", "established", "streamlined", "executed",
                    "drove", "spearheaded"}
    for idx, bullet in enumerate(resume_bullets):
        if bullet not in weak_bullets:
            continue
        missing_elements = []
        if not any(bullet.strip().lower().startswith(v) for v in strong_verbs):
            missing_elements.append("action_verb")
        if not re.search(r'\d+%|[\$₹€£]\s*[\d,]+|\d+\+?\s*(years|months|people|team|users|clients)', bullet, re.I):
            missing_elements.append("metric")
        signals.append({
            "type": "STRENGTHEN_BULLET",
            "bullet_id": idx,
            "original": bullet,
            "instruction": "Rewrite using a strong action verb and quantify the impact.",
            "missing_elements": missing_elements,
        })

    # Title alignment
    title_match_pct = keyword_alignment.get("title_match_pct", 100.0)
    if jd_title and title_match_pct < 70:
        signals.append({
            "type": "TITLE_ALIGNMENT",
            "target_keyword": jd_title,
            "instruction": f"Consider alignment with target role '{jd_title}'.",
            "confidence": "medium",
        })

    # Structural fixes
    structural_issues = pillar1.get("structural_issues", [])
    for issue in structural_issues:
        fix_msg = STRUCTURAL_FIX_LIBRARY.get(issue, f"Fix the structural issue: {issue}")
        signals.append({
            "type": "STRUCTURAL_FIX",
            "issue": issue,
            "instruction": fix_msg,
        })

    # Soft skills
    for skill in missing_soft:
        signals.append({
            "type": "SUMMARY_ENRICHMENT",
            "target_keyword": skill,
            "instruction": f"If '{skill}' is demonstrated, surface it in the summary.",
        })

    priority_order = {
        "REPHRASE": 0, "STRENGTHEN_BULLET": 1, "TITLE_ALIGNMENT": 2,
        "STRUCTURAL_FIX": 3, "SUMMARY_ENRICHMENT": 4, "GAP_FLAG": 5,
    }
    signals.sort(key=lambda s: priority_order.get(s["type"], 99))
    return signals


def truth_validate(
    original_resume: str,
    rewritten_resume: str,
    optimization_signals: List[dict],
) -> dict:
    violations = []
    gap_flagged_keywords = {
        s["target_keyword"].lower()
        for s in optimization_signals
        if s.get("type") == "GAP_FLAG" and s.get("target_keyword")
    }

    original_lower = original_resume.lower()
    rewritten_lower = rewritten_resume.lower()

    for kw in gap_flagged_keywords:
        pattern = r'\b' + re.escape(kw) + r'\b'
        was_in_original = bool(re.search(pattern, original_lower))
        is_in_rewritten = bool(re.search(pattern, rewritten_lower))
        if is_in_rewritten and not was_in_original:
            violations.append({
                "claim": kw,
                "issue": f"Added keyword '{kw}' which was explicitly marked as a GAP_FLAG — no evidence in original resume.",
                "severity": "BLOCKING",
            })

    original_numbers = set(re.findall(r'\b\d[\d,.]*%?\b', original_resume))
    rewritten_numbers = set(re.findall(r'\b\d[\d,.]*%?\b', rewritten_resume))
    invented_numbers = rewritten_numbers - original_numbers
    suspicious_numbers = {
        n for n in invented_numbers
        if not re.match(r'^(19|20)\d{2}$', n)
        and float(re.sub(r'[,]', '', n.replace('%', ''))) > 5
    }
    for num in suspicious_numbers:
        violations.append({
            "claim": num,
            "issue": f"Metric '{num}' appears in the rewrite but has no basis in the original resume.",
            "severity": "BLOCKING",
        })

    original_years = set(re.findall(r'\b(19\d{2}|20\d{2})\b', original_resume))
    rewritten_years = set(re.findall(r'\b(19\d{2}|20\d{2})\b', rewritten_resume))
    invented_years = rewritten_years - original_years
    for yr in invented_years:
        violations.append({
            "claim": yr,
            "issue": f"Year '{yr}' appears in the rewrite but is absent from the original resume.",
            "severity": "BLOCKING",
        })

    if violations:
        return {"status": "REJECTED", "violations": violations}
    return {"status": "APPROVED", "violations": []}


def generate_diff_report(
    original_bullets: List[str],
    rewritten_bullets: List[str],
    signals_applied: List[dict],
    score_before: float,
    score_after: float,
) -> dict:
    bullets_changed = []
    min_len = min(len(original_bullets), len(rewritten_bullets))

    for i in range(min_len):
        if original_bullets[i].strip() != rewritten_bullets[i].strip():
            reason = "Rewritten to improve clarity, keyword alignment, or impact language."
            for sig in signals_applied:
                if sig.get("bullet_id") == i or sig.get("original", "").strip() == original_bullets[i].strip():
                    reason = sig.get("instruction", reason)
                    break
            bullets_changed.append({
                "before": original_bullets[i],
                "after": rewritten_bullets[i],
                "reason": reason,
            })

    rephrase_signals = [s for s in signals_applied if s.get("type") == "REPHRASE"]
    gap_signals      = [s for s in signals_applied if s.get("type") == "GAP_FLAG"]
    structural_fixes = [s for s in signals_applied if s.get("type") == "STRUCTURAL_FIX"]

    return {
        "bullets_changed":            bullets_changed,
        "keywords_added":             [s["target_keyword"] for s in rephrase_signals if s.get("target_keyword")],
        "keywords_flagged_not_added": [s["target_keyword"] for s in gap_signals if s.get("target_keyword")],
        "structural_fixes_applied":   [s["instruction"] for s in structural_fixes],
        "score_before":               round(score_before, 1),
        "score_after":                round(score_after, 1),
        "score_delta":                round(score_after - score_before, 1),
    }
