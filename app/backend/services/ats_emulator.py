"""
ATS Emulator — rule-based scoring that simulates how an ATS system evaluates a resume.
Implements the specification in ats_algo.md.
"""
import re
import math
from typing import List, Optional, Tuple, Dict
from services.skill_ontology import find_matches_with_ontology

def fuzzy_contains(text_lower: str, term: str) -> bool:
    """Check if a term is present in the lowercased text with basic boundary checks."""
    pattern = r'\b' + re.escape(term.lower()) + r'\b'
    return bool(re.search(pattern, text_lower))

def extract_bullets(text: str) -> List[str]:
    """Extract experience bullets from resume text."""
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
    """Check if dates are formatted consistently."""
    # Simple check for patterns like "2018 - 2022", "05/2018", "May 2018"
    month_year_pattern = r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b'
    numeric_date_pattern = r'\b\d{2}/\d{4}\b'
    year_only_pattern = r'\b\d{4}\s*[-–—]\s*(Present|\d{4})\b'
    
    has_my = bool(re.search(month_year_pattern, text, re.I))
    has_nd = bool(re.search(numeric_date_pattern, text))
    has_yo = bool(re.search(year_only_pattern, text))
    
    # If it uses only one predominant style, it's consistent
    styles = [has_my, has_nd, has_yo]
    return sum(styles) <= 1 or (has_my and not has_nd) or (has_nd and not has_my)

def detect_employment_gaps_and_date_issues(text: str) -> Tuple[List[str], List[str]]:
    """Detect employment gaps (>6 months) or date logic inconsistencies."""
    gaps = []
    date_issues = []
    
    # Find all year ranges, e.g. "2018 - 2021", "2015-2015"
    years = [int(y) for y in re.findall(r'\b(19\d{2}|20\d{2})\b', text)]
    if years:
        # Check for backwards dates (e.g. starting in 2021 and ending in 2018)
        # We find ranges specifically
        ranges = re.findall(r'\b(19\d{2}|20\d{2})\s*[-–—]\s*(19\d{2}|20\d{2})\b', text)
        for r_start, r_end in ranges:
            if int(r_start) > int(r_end):
                date_issues.append(f"Inconsistent date range: {r_start} to {r_end}")
                
        # Check for gap: sort years and check intervals
        unique_years = sorted(list(set(years)))
        for i in range(len(unique_years) - 1):
            diff = unique_years[i+1] - unique_years[i]
            if diff > 3: # If there's more than a 3 year difference between mentioned years, flag a potential gap
                gaps.append(f"Potential career gap between {unique_years[i]} and {unique_years[i+1]}")
                
    return gaps, date_issues

def check_filename_professional(filename: Optional[str]) -> bool:
    """Check if the filename is professional."""
    if not filename:
        return True
    fn_lower = filename.lower()
    unprofessional_terms = ["draft", "final_v", "v1", "v2", "v3", "temp", "copy", "untitled"]
    if any(term in fn_lower for term in unprofessional_terms):
        return False
    if "resume" in fn_lower or "cv" in fn_lower or "profile" in fn_lower:
        return True
    return False

def check_email_format(text: str) -> bool:
    """Check if email matches professional format."""
    email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', text)
    if not email_match:
        return False
    email = email_match.group(0).lower()
    unprofessional_terms = ["cool", "sexy", "gamer", "playa", "baby", "love", "crazy", "stud"]
    if any(term in email for term in unprofessional_terms):
        return False
    return True

def run_grammar_check(text: str) -> List[str]:
    """Run basic rule-based grammar and spelling checks."""
    issues = []
    # 1. Sentences not starting with capital letters (in bullet points)
    # 2. Common spelling mistakes
    common_typos = {
        "recieve": "receive", "seperate": "separate", "definately": "definitely",
        "untill": "until", "commited": "committed", "sucessful": "successful",
        "enviroment": "environment", "goverment": "government"
    }
    text_lower = text.lower()
    for typo, correct in common_typos.items():
        if fuzzy_contains(text_lower, typo):
            issues.append(f"Spelling: Found '{typo}', did you mean '{correct}'?")
            
    # Check for lowercase bullet points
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

def emulate_ats_score(
    resume_text: str,
    jd_skills: Optional[List[str]] = None,
    jd_text: Optional[str] = None,
    file_bytes: Optional[bytes] = None,
    filename: Optional[str] = None
) -> dict:
    """
    Run the two-pillar ATS algorithm specified in ats_algo.md.
    Supports Resume-only and Resume + JD modes.
    """
    resume_lower = resume_text.lower()
    bullets = extract_bullets(resume_text)
    if not bullets:
        # Fallback to lines if no bullets detected
        bullets = [l.strip() for l in resume_text.split('\n') if len(l.strip()) > 30][:15]
    
    # ----------------------------------------------------
    # PILLAR 1: ATS Compatibility (Weight: 60% with JD, 50% without JD)
    # ----------------------------------------------------
    
    # A. Structural Parseability Checks (Enhancv "ATS essentials")
    file_size_mb = len(file_bytes) / (1024 * 1024) if file_bytes else 0.5
    
    structural_checks = {
        "file_format_ok": filename.lower().endswith(('.pdf', '.docx')) if filename else True,
        "file_size_ok": file_size_mb <= 5.0,
        "no_tables_columns": not bool(re.search(r'[│║═─┼┬┴┤├]', resume_text)) and resume_text.count('\t') < 12,
        "no_headers_footers": "page 1 of" not in resume_lower and "curriculum vitae" not in resume_lower,
        "standard_fonts": not bool(re.search(r'[\u4e00-\u9fff\u3040-\u30ff]', resume_text)), # No East Asian character sets unless specified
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
        # Resume + JD Mode
        if not jd_skills:
            # Simple keyword extraction from JD text if jd_skills is empty
            jd_skills = []
            from services.resume_parser import SKILL_KEYWORDS
            for kw in SKILL_KEYWORDS:
                if fuzzy_contains(jd_text, kw):
                    jd_skills.append(kw)
        
        # Split into hard and soft skills for fine-grained check
        # We classify soft skills based on common terms
        soft_skill_keywords = {"leadership", "communication", "management", "collaboration", "agile", "scrum", "problem solving"}
        jd_hard = [s for s in jd_skills if s.lower() not in soft_skill_keywords]
        jd_soft = [s for s in jd_skills if s.lower() in soft_skill_keywords]
        
        # Hard skills match
        matched_hard, missing_hard = find_matches_with_ontology(bullets, jd_hard) if jd_hard else ([], [])
        # Fallback to text search if no bullets found
        if not matched_hard and jd_hard:
            matched_hard = [s for s in jd_hard if fuzzy_contains(resume_lower, s)]
            missing_hard = [s for s in jd_hard if s not in matched_hard]
            
        hard_match_pct = (len(matched_hard) / max(len(jd_hard), 1)) * 100
        
        # Soft skills match
        matched_soft = [s for s in jd_soft if fuzzy_contains(resume_lower, s)]
        missing_soft = [s for s in jd_soft if s not in matched_soft]
        soft_match_pct = (len(matched_soft) / max(len(jd_soft), 1)) * 100
        
        # Job Title Match
        jd_title_match = 0.0
        # If jd_text is available, try to find a title, otherwise use generic checks
        jd_title = ""
        if jd_text:
            title_match = re.search(r'(?:role|title|position)\s*:\s*(.+)', jd_text, re.I)
            if title_match:
                jd_title = title_match.group(1).strip().lower()
        
        if not jd_title and jd_skills:
            jd_title = jd_skills[0].lower() # fallback
            
        if jd_title:
            # Check if title appears in resume
            if fuzzy_contains(resume_lower, jd_title):
                jd_title_match = 100.0
            else:
                # Fuzzy partial matches
                words = jd_title.split()
                matches_count = sum(1 for w in words if len(w) > 3 and fuzzy_contains(resume_lower, w))
                jd_title_match = (matches_count / max(len(words), 1)) * 100.0
        else:
            jd_title_match = 80.0 # Default if no title specified
            
        # Education Match
        edu_match_pct = 100.0
        if jd_text and any(kw in jd_text.lower() for kw in ["bachelor", "master", "phd", "degree", "b.s", "m.s"]):
            # Required degree mentioned
            has_degree = any(kw in resume_lower for kw in ["bachelor", "master", "phd", "degree", "b.s", "m.s", "b.tech", "m.tech", "b.e", "m.e"])
            edu_match_pct = 100.0 if has_degree else 40.0
            
        # Other keywords
        other_match_pct = 90.0 # Default fallback
        
        # Combined Keyword Score (Normalized)
        # Weights: hard 35%, title 15%, soft 10%, edu 10%, other 10% (Sum = 80%)
        keyword_score = (
            0.35 * hard_match_pct +
            0.15 * jd_title_match +
            0.10 * soft_match_pct +
            0.10 * edu_match_pct +
            0.10 * other_match_pct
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
        # Resume-only Mode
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
        
    # ----------------------------------------------------
    # PILLAR 2: Content Quality (Weight: 40% with JD, 50% without JD)
    # ----------------------------------------------------
    
    # 1. Quantified Impact (30%)
    quantified_count = sum(1 for b in bullets if bool(re.search(r'\d+%', b)) or bool(re.search(r'[\$₹€£]\s*[\d,]+', b)) or bool(re.search(r'\d+\+?\s*(years|months|people|team|users|clients)', b, re.I)))
    quant_score = (quantified_count / max(len(bullets), 1)) * 100
    
    # 2. Action Verbs (20%)
    strong_verbs = ["led", "managed", "developed", "implemented", "designed", "built", "created",
                    "increased", "reduced", "improved", "delivered", "launched", "optimized",
                    "architected", "established", "streamlined", "executed", "drove", "spearheaded"]
    strong_start_count = sum(1 for b in bullets if any(b.strip().lower().startswith(v) for v in strong_verbs))
    verb_score = (strong_start_count / max(len(bullets), 1)) * 100
    
    # Weak phrases check
    weak_phrases_count = sum(resume_lower.count(p) for p in ["responsible for", "duties included", "worked on"])
    
    # 3. Bullet quality & length (15%)
    length_ok_count = sum(1 for b in bullets if 8 <= len(b.split()) <= 30)
    bullet_quality_score = (length_ok_count / max(len(bullets), 1)) * 100
    
    # 4. Repetition check (10%)
    words = [w for w in re.findall(r'\b[a-z]{3,}\b', resume_lower) if w not in ["with", "from", "that", "this", "have", "been"]]
    word_freq = {}
    for w in words:
        word_freq[w] = word_freq.get(w, 0) + 1
    
    overused = [w for w, c in word_freq.items() if c > 5]
    repetition_score = max(0, 100 - (len(overused) * 5))
    
    # 5. Grammar & spelling (15%)
    grammar_issues = run_grammar_check(resume_text)
    grammar_score = max(0, 100 - (len(grammar_issues) * 10))
    
    # 6. Red flags (10%)
    gaps, date_issues = detect_employment_gaps_and_date_issues(resume_text)
    buzzword_stuffing = len([w for w, c in word_freq.items() if c > 12]) > 0
    redflag_penalty = len(gaps)*10 + len(date_issues)*10 + (20 if buzzword_stuffing else 0)
    redflag_score = max(0, 100 - redflag_penalty)
    
    # Combine Pillar 2
    content_quality_score = (
        0.30 * quant_score +
        0.20 * verb_score +
        0.15 * bullet_quality_score +
        0.10 * repetition_score +
        0.15 * grammar_score +
        0.10 * redflag_score
    )
    
    # ----------------------------------------------------
    # FINAL WEIGHTED COMBINATION
    # ----------------------------------------------------
    if has_jd:
        final_score = 0.6 * pillar1_score + 0.4 * content_quality_score
    else:
        final_score = 0.5 * pillar1_score + 0.5 * content_quality_score
        
    final_score = round(final_score, 1)
    
    # Rate
    if final_score >= 80:
        rating = "Strong — mostly good"
    elif final_score >= 75:
        rating = "Good — likely to pass ATS"
    elif final_score >= 60:
        rating = "Needs improvement"
    else:
        rating = "High risk of ATS rejection"
        
    # Formatting recommendations list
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
        
    return {
        "overall_score": final_score,
        "rating": rating,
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


# =============================================================================
# ATS v2 — Optimization Signal Layer
# =============================================================================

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


def _find_related_evidence(resume_bullets: List[str], keyword: str) -> Optional[Tuple[int, str]]:
    """
    Check if any existing bullet demonstrates experience related to the given keyword.
    Returns (bullet_index, bullet_text) if found, else None.
    Uses keyword-family heuristics (e.g. DynamoDB → NoSQL → MongoDB).
    """
    # Domain-family mappings — if the JD keyword belongs to a family,
    # any member of that family counts as adjacent evidence.
    KEYWORD_FAMILIES: Dict[str, List[str]] = {
        "mongodb":       ["nosql", "dynamodb", "couchdb", "cassandra", "firestore", "documentdb"],
        "dynamodb":      ["nosql", "mongodb", "couchdb", "cassandra"],
        "postgresql":    ["sql", "mysql", "rdbms", "relational", "oracle", "mssql", "database"],
        "mysql":         ["sql", "postgresql", "rdbms", "relational", "database"],
        "kubernetes":    ["k8s", "docker", "container", "orchestration", "helm"],
        "docker":        ["container", "kubernetes", "k8s", "compose"],
        "react":         ["frontend", "javascript", "typescript", "vue", "angular", "ui"],
        "angular":       ["frontend", "javascript", "typescript", "react", "vue"],
        "tensorflow":    ["ml", "machine learning", "deep learning", "pytorch", "keras", "model"],
        "pytorch":       ["ml", "machine learning", "deep learning", "tensorflow", "keras"],
        "aws":           ["cloud", "azure", "gcp", "ec2", "lambda", "s3"],
        "azure":         ["cloud", "aws", "gcp", "microsoft cloud"],
        "gcp":           ["cloud", "aws", "azure", "google cloud"],
        "kafka":         ["streaming", "event-driven", "rabbitmq", "pubsub", "messaging"],
        "spark":         ["big data", "hadoop", "data pipeline", "pyspark", "etl"],
        "graphql":       ["api", "rest", "restful", "endpoint", "query"],
    }
    kw_lower = keyword.lower()
    family = KEYWORD_FAMILIES.get(kw_lower, [])

    for idx, bullet in enumerate(resume_bullets):
        bullet_lower = bullet.lower()
        # Direct mention
        if kw_lower in bullet_lower:
            return (idx, bullet)
        # Family match
        if any(f in bullet_lower for f in family):
            return (idx, bullet)
    return None


def generate_optimization_signals(
    pillar1: dict,
    pillar2: dict,
    resume_bullets: List[str],
    jd_title: str = "",
    resume_titles: Optional[List[str]] = None,
) -> List[dict]:
    """
    Optimization Signal Layer (v2 spec §3).
    Converts every score deficiency into a typed, machine-actionable instruction.

    Signal types:
      REPHRASE            — keyword missing but related evidence exists; safe to reframe
      GAP_FLAG            — keyword missing, no evidence; LLM must NOT add it
      STRENGTHEN_BULLET   — bullet lacks action verb or quantification
      TITLE_ALIGNMENT     — resume title poorly matches JD title
      STRUCTURAL_FIX      — ATS structural check failed (deterministic fix)
      SUMMARY_ENRICHMENT  — soft skill missing; surface in summary if implied by bullets
    """
    signals: List[dict] = []

    # ── 1. Missing hard skills ──────────────────────────────────────────────
    keyword_alignment = pillar1.get("keyword_alignment", {})
    missing_hard = keyword_alignment.get("hard_skills", {}).get("missing", [])
    for kw in missing_hard:
        evidence = _find_related_evidence(resume_bullets, kw)
        if evidence:
            bullet_idx, bullet_text = evidence
            signals.append({
                "type": "REPHRASE",
                "target_keyword": kw,
                "instruction": (
                    f"Resume already demonstrates related experience in bullet #{bullet_idx + 1}: "
                    f'"{bullet_text[:100]}". '
                    f"Reframe using the term '{kw}' if accurate, without changing the underlying fact."
                ),
                "evidence_bullet_id": bullet_idx,
                "confidence": "high",
            })
        else:
            signals.append({
                "type": "GAP_FLAG",
                "target_keyword": kw,
                "instruction": (
                    f"No evidence of '{kw}' anywhere in resume. "
                    f"Do NOT add this keyword — flag as a genuine skill gap "
                    f"for the candidate to address separately (course, project, etc.)."
                ),
                "confidence": "n/a",
            })

    # ── 2. Weak bullets (no quantification or no action verb) ──────────────
    weak_bullets: List[str] = pillar2.get("weak_bullets", [])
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
            "instruction": (
                "Rewrite using a strong action verb and, if a metric exists "
                "elsewhere in source material, quantify the impact. "
                "Do not invent a number that isn't grounded in provided context."
            ),
            "missing_elements": missing_elements,
        })

    # ── 3. Job title mismatch ───────────────────────────────────────────────
    title_match_pct = keyword_alignment.get("title_match_pct", 100.0)
    if jd_title and title_match_pct < 70:
        signals.append({
            "type": "TITLE_ALIGNMENT",
            "target_keyword": jd_title,
            "instruction": (
                "Do not fabricate a title change on past roles. Instead, "
                "consider adding the JD title as a parenthetical alias only "
                "if the role scope genuinely matches (e.g. 'Software Engineer "
                "(Data Engineering focus)'), or surface it once in the summary."
            ),
            "confidence": "medium",
        })

    # ── 4. Structural issues (deterministic — no LLM judgment needed) ──────
    structural_issues: List[str] = pillar1.get("structural_issues", [])
    for issue in structural_issues:
        fix_msg = STRUCTURAL_FIX_LIBRARY.get(issue, f"Fix the structural issue: {issue}")
        signals.append({
            "type": "STRUCTURAL_FIX",
            "issue": issue,
            "instruction": fix_msg,
        })

    # ── 5. Missing soft skills → summary enrichment ────────────────────────
    missing_soft = keyword_alignment.get("soft_skills", {}).get("missing", [])
    for skill in missing_soft:
        signals.append({
            "type": "SUMMARY_ENRICHMENT",
            "target_keyword": skill,
            "instruction": (
                f"If '{skill}' is genuinely demonstrated in bullets "
                f"(e.g. cross-team work implies collaboration), surface it "
                f"once in the professional summary. Never list soft skills as a bare keyword dump."
            ),
        })

    # Sort: REPHRASE and STRENGTHEN_BULLET first (highest score impact),
    # GAP_FLAG last (informational only).
    priority_order = {
        "REPHRASE": 0, "STRENGTHEN_BULLET": 1, "TITLE_ALIGNMENT": 2,
        "STRUCTURAL_FIX": 3, "SUMMARY_ENRICHMENT": 4, "GAP_FLAG": 5,
    }
    signals.sort(key=lambda s: priority_order.get(s["type"], 99))
    return signals


# =============================================================================
# ATS v2 — Truth Validation Gate  (rule-based, NOT an LLM call)
# =============================================================================

def truth_validate(
    original_resume: str,
    rewritten_resume: str,
    optimization_signals: List[dict],
) -> dict:
    """
    Truth Validation Gate (v2 spec §4).
    Checks every new or changed claim in the rewritten resume.
    Returns { "status": "APPROVED" } or { "status": "REJECTED", "violations": [...] }.

    Checks:
      1. GAP_FLAG keywords — must not appear as newly added skills
      2. Metrics — numbers that appear in rewritten but not in original are flagged
      3. Dates — any year/date present in rewritten but absent from original is flagged
    """
    violations: List[dict] = []

    # Build set of keywords that are hard-banned (GAP_FLAG signals)
    gap_flagged_keywords = {
        s["target_keyword"].lower()
        for s in optimization_signals
        if s.get("type") == "GAP_FLAG" and s.get("target_keyword")
    }

    original_lower = original_resume.lower()
    rewritten_lower = rewritten_resume.lower()

    # ── Check 1: GAP_FLAG keywords must not appear in the rewrite ──────────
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

    # ── Check 2: New metrics must be grounded in original ──────────────────
    original_numbers = set(re.findall(r'\b\d[\d,.]*%?\b', original_resume))
    rewritten_numbers = set(re.findall(r'\b\d[\d,.]*%?\b', rewritten_resume))
    invented_numbers = rewritten_numbers - original_numbers
    # Allow small numbers (years like 2020, counts ≤ 5) — flag only large claimed metrics
    suspicious_numbers = {
        n for n in invented_numbers
        if not re.match(r'^(19|20)\d{2}$', n)   # not a year
        and float(re.sub(r'[,]', '', n.replace('%', ''))) > 5
    }
    for num in suspicious_numbers:
        violations.append({
            "claim": num,
            "issue": f"Metric '{num}' appears in the rewrite but has no basis in the original resume.",
            "severity": "BLOCKING",
        })

    # ── Check 3: Dates must not be invented ────────────────────────────────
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


# =============================================================================
# ATS v2 — Diff Engine
# =============================================================================

def generate_diff_report(
    original_bullets: List[str],
    rewritten_bullets: List[str],
    signals_applied: List[dict],
    score_before: float,
    score_after: float,
) -> dict:
    """
    Diff Engine (v2 spec §5).
    Produces a human-readable before/after breakdown for the user.
    Shows exactly which bullets changed, why, and what evidence justified it.
    """
    bullets_changed: List[dict] = []
    min_len = min(len(original_bullets), len(rewritten_bullets))

    for i in range(min_len):
        if original_bullets[i].strip() != rewritten_bullets[i].strip():
            # Find the signal that caused this change (match by bullet_id or original text)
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

