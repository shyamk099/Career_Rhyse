# ATS Resume Match Score — Algorithm Specification

Reference sources studied: **Enhancv Resume Checker** (27 checks / 7 categories), **1MillionResume Resume Checker** (18+ checks, 2 pillars), **Jobscan Match Rate** (5 weighted priorities). This spec synthesizes the common pattern used by all three into one implementable algorithm.

---

## 1. What These Tools Actually Score (Common Pattern)

All three tools converge on the **same two-pillar structure**, just named differently:

| Pillar | Enhancv calls it | 1MillionResume calls it | Jobscan calls it |
|---|---|---|---|
| Can the ATS parse & find the right keywords? | "Proportion of content we can interpret" | "ATS Compatibility" | "Searchability" + "Match Rate" |
| Is the content actually good? | "What the checker identifies" (quantified impact, clarity) | "Content Effectiveness / Impact" | "Recruiter tips" (don't affect score) |

**Key insight from all three:** there is no universal, official "ATS score" — every tool builds its own proxy score by (a) simulating how an ATS would parse the resume and (b) checking keyword/skill overlap against a job description. None of them treat resume word count or "measurable results" as part of the *keyword match* score — those live in a separate content-quality score. We'll keep that same separation.

---

## 2. Two-Pillar Score Architecture

```
FINAL_SCORE = (W1 × ATS_Compatibility_Score) + (W2 × Content_Quality_Score)

Default weights: W1 = 0.6, W2 = 0.4
(ATS compatibility gets more weight because a resume that isn't
parsed correctly never even reaches pillar 2 in real life)
```

---

## 3. Pillar 1 — ATS Compatibility Score

This pillar answers: *"Can the ATS correctly extract my info, and does it contain the right keywords for this job?"*

### 3.1 Sub-components

| Component | Weight (within Pillar 1) | Source pattern |
|---|---|---|
| Hard skills match | 35% | Jobscan weighs hard skills highest |
| Job title match | 15% | Jobscan: exact title match → 3.5x interview rate |
| Soft skills match | 10% | Jobscan |
| Education / certification match | 10% | Jobscan ("when advanced degree included in JD") |
| Other keywords (tools, domain terms) | 10% | Jobscan "other keywords" |
| Structural parseability | 20% | Enhancv "ATS essentials" + 1MillionResume "mandatory data checks" |

### 3.2 Algorithm

```
FUNCTION calculate_ats_compatibility(resume_text, resume_file, jd_text):

    # ---- Step A: Extract structured keyword sets from JD ----
    jd_hard_skills   = extract_hard_skills(jd_text)      # technical skills, tools, platforms
    jd_soft_skills   = extract_soft_skills(jd_text)      # communication, leadership, etc.
    jd_title         = extract_job_title(jd_text)
    jd_education     = extract_education_requirement(jd_text)
    jd_other_kw      = extract_other_keywords(jd_text)   # industry buzzwords, certs, domain terms

    # ---- Step B: Match each set against resume ----
    hard_match_pct  = fuzzy_overlap(jd_hard_skills, resume_text)   # % of JD hard skills found
    soft_match_pct  = fuzzy_overlap(jd_soft_skills, resume_text)
    title_match_pct = title_similarity(jd_title, extract_resume_titles(resume_text))
    edu_match_pct   = education_match(jd_education, extract_resume_education(resume_text))
    other_match_pct = fuzzy_overlap(jd_other_kw, resume_text)

    keyword_score = (0.35 * hard_match_pct +
                      0.15 * title_match_pct +
                      0.10 * soft_match_pct +
                      0.10 * edu_match_pct +
                      0.10 * other_match_pct) / 0.80 * 100
                      # normalized against the 80% these 5 components represent

    # ---- Step C: Structural / parseability checks (Enhancv "ATS essentials") ----
    structural_checks = {
        "file_format_ok":        check_file_type(resume_file),           # .docx or .pdf, not .jpg/.png
        "file_size_ok":          check_file_size(resume_file, max_mb=5),
        "no_tables_columns":     check_no_complex_layout(resume_file),   # tables/columns/text-boxes confuse parsers
        "no_headers_footers":    check_no_header_footer_text(resume_file),
        "standard_fonts":        check_standard_fonts(resume_file),
        "essential_sections":    check_sections_present(resume_text, 
                                    ["experience", "education", "skills", "contact"]),
        "contact_parseable":     check_contact_info_extractable(resume_text),  # email, phone regex-matchable
        "professional_email":    check_email_format(resume_text),         # not "coolguy99@..."
        "consistent_dates":      check_date_format_consistency(resume_text),
        "no_broken_links":       check_hyperlinks_valid(resume_file),
        "filename_ok":           check_filename_professional(resume_file) # "John_Doe_Resume.pdf" not "resume_final_v3.pdf"
    }
    structural_score = (count_true(structural_checks) / len(structural_checks)) * 100

    # ---- Step D: Combine ----
    ats_compatibility_score = (0.80 * keyword_score) + (0.20 * structural_score)

    RETURN {
        "score": round(ats_compatibility_score, 1),
        "hard_skills": {"matched": ..., "missing": ..., "pct": hard_match_pct},
        "soft_skills": {"matched": ..., "missing": ..., "pct": soft_match_pct},
        "title_match_pct": title_match_pct,
        "education_match_pct": edu_match_pct,
        "structural_issues": [k for k,v in structural_checks.items() if not v]
    }
```

### 3.3 Keyword extraction detail (how `extract_hard_skills` etc. actually work)

```
FUNCTION extract_hard_skills(jd_text):
    candidates = []

    # Method 1 — Dictionary/taxonomy lookup (fast, high precision)
    skills_db = load_skills_taxonomy()   # curated DB: languages, frameworks, tools, platforms
    candidates += [s for s in skills_db if fuzzy_contains(jd_text, s)]

    # Method 2 — NLP extraction (catches skills not in the taxonomy)
    noun_phrases = extract_noun_chunks(jd_text)          # spaCy or similar
    tech_entities = extract_named_entities(jd_text, types=["PRODUCT","ORG","TECH"])
    candidates += filter_plausible_skills(noun_phrases + tech_entities)

    # Method 3 — Section-weighted emphasis (Jobscan-style priority)
    required_section  = extract_section(jd_text, ["requirements","must have","required qualifications"])
    preferred_section = extract_section(jd_text, ["nice to have","preferred","bonus","plus"])

    FOR each candidate:
        IF candidate in required_section:  weight = 2.0
        ELIF candidate in preferred_section: weight = 1.0
        ELSE: weight = 1.5   # mentioned generally in JD body

    dedupe_and_normalize(candidates)   # merge "JS"/"Javascript", singular/plural, tense variants
    RETURN weighted, deduped list
```

---

## 4. Pillar 2 — Content Quality Score

This pillar answers: *"Even if the ATS parses it fine, is this actually a strong, credible resume?"* (Enhancv's "content" + "recruiter red flags" categories; 1MillionResume's "content effectiveness").

### 4.1 Sub-components

| Component | Weight (within Pillar 2) | What it checks |
|---|---|---|
| Quantified impact | 30% | Bullets with numbers/metrics vs. vague duty statements |
| Action verb usage | 20% | Bullets start with strong verbs (Led, Built) not "Responsible for" |
| Bullet quality & length | 15% | Not too long/short, no run-on sentences |
| Repetition check | 10% | Same words/phrases overused |
| Grammar & spelling | 15% | Standard NLP grammar check |
| Red flags | 10% | Unexplained employment gaps, inconsistent dates, generic buzzword stuffing |

### 4.2 Algorithm

```
FUNCTION calculate_content_quality(resume_text):

    bullets = extract_bullet_points(resume_text)

    # --- Quantified impact ---
    quantified = [b for b in bullets if contains_number_or_percent(b)]
    quant_score = (len(quantified) / len(bullets)) * 100

    # --- Action verbs ---
    strong_start = [b for b in bullets if starts_with_action_verb(b)]
    verb_score = (len(strong_start) / len(bullets)) * 100
    weak_phrases = count_occurrences(resume_text, 
                     ["responsible for", "duties included", "worked on"])

    # --- Bullet quality ---
    length_ok = [b for b in bullets if 8 <= word_count(b) <= 30]
    bullet_quality_score = (len(length_ok) / len(bullets)) * 100

    # --- Repetition ---
    word_freq = frequency_map(resume_text, exclude_stopwords=True)
    overused = [w for w,c in word_freq.items() if c > repetition_threshold(len(resume_text))]
    repetition_score = 100 - (len(overused) * penalty_per_overused_word)

    # --- Grammar & spelling ---
    grammar_issues = run_grammar_check(resume_text)   # e.g. LanguageTool
    grammar_score = 100 - (len(grammar_issues) * penalty_per_error)

    # --- Red flags ---
    gaps = detect_employment_gaps(resume_text)               # >6 month unexplained gaps
    date_inconsistencies = check_date_logic(resume_text)      # overlapping/impossible dates
    buzzword_stuffing = detect_keyword_stuffing(resume_text)  # unnatural repetition of one term
    redflag_penalty = len(gaps)*5 + len(date_inconsistencies)*5 + (10 if buzzword_stuffing else 0)
    redflag_score = max(0, 100 - redflag_penalty)

    content_quality_score = (
        0.30 * quant_score +
        0.20 * verb_score +
        0.15 * bullet_quality_score +
        0.10 * repetition_score +
        0.15 * grammar_score +
        0.10 * redflag_score
    )

    RETURN {
        "score": round(content_quality_score, 1),
        "quantified_bullets": f"{len(quantified)}/{len(bullets)}",
        "weak_bullets": [b for b in bullets if b not in strong_start],
        "grammar_issues": grammar_issues,
        "flags": {"gaps": gaps, "date_issues": date_inconsistencies}
    }
```

---

## 5. Final Combination & Report

```
FUNCTION calculate_final_ats_score(resume_file, jd_text=None):

    resume_text = extract_text(resume_file)

    IF jd_text is provided:
        pillar1 = calculate_ats_compatibility(resume_text, resume_file, jd_text)
        pillar2 = calculate_content_quality(resume_text)
        final_score = 0.6 * pillar1.score + 0.4 * pillar2.score
    ELSE:
        # Resume-only mode: no JD, so keyword matching is skipped;
        # structural + content quality carry full weight (see Section 6)
        pillar1 = calculate_structural_only(resume_text, resume_file)
        pillar2 = calculate_content_quality(resume_text)
        final_score = 0.5 * pillar1.score + 0.5 * pillar2.score

    RETURN {
        "overall_score": round(final_score),
        "rating": rate(final_score),      # see table below
        "ats_compatibility": pillar1,
        "content_quality": pillar2,
        "top_missing_keywords": sort_by_weight_desc(pillar1.missing_keywords)[:10],
        "priority_fixes": generate_prioritized_suggestions(pillar1, pillar2)
    }

FUNCTION rate(score):
    IF score >= 80: RETURN "Strong — mostly good"      # Enhancv threshold
    IF score >= 75: RETURN "Good — likely to pass ATS"  # Jobscan/1MillionResume threshold
    IF score >= 60: RETURN "Needs improvement"
    ELSE: RETURN "High risk of ATS rejection"
```

### 5.1 Score benchmarks (from reference sites)

| Score | Enhancv | 1MillionResume | Jobscan |
|---|---|---|---|
| Good/target threshold | 80+ | 75+ | 75–80% match rate |
| Meaning | "mostly good" | "ready to apply" | "strongly aligned" |

*(All three explicitly warn: a high score ≠ guaranteed interview — it just means the resume is more likely to survive the automated screening step.)*

---

## 6. Type 1 vs Type 2 — Confirmed Two Modes

| | **Resume-only** | **Resume + JD** |
|---|---|---|
| Keyword matching | ❌ skipped (no JD to match against) | ✅ core of Pillar 1 |
| Structural checks | ✅ full weight | ✅ full weight |
| Content quality checks | ✅ full weight | ✅ full weight |
| Title/education match | ❌ | ✅ |
| Output | General resume health + best-practice suggestions | Job-specific match %, missing keywords, tailoring suggestions |
| Matches which reference tool mode | Enhancv/1MillionResume "upload only" flow | Jobscan match rate / Enhancv "paste JD" flow / 1MillionResume "Resume JD Matcher" |

---

## 7. Anti-Gaming Safeguards (from Jobscan's own warnings)

Real-world lesson from research: don't let the algorithm reward keyword stuffing.

```
- Cap the score contribution of any single repeated keyword (diminishing returns after ~3 mentions)
- Detect hidden text tricks: white-on-white font, 0pt font size, keywords in alt-text → flag as violation, not bonus
- Penalize unnatural keyword density (keyword appears far more than natural language would predict)
- Distinguish "keyword present" from "keyword used in credible context" 
  (e.g. "Python" inside a real bullet with a verb+outcome > "Python" dumped in a list of 40 skills)
```

---

## 8. Suggested Tech Stack for Implementation

| Task | Tool options |
|---|---|
| PDF/DOCX text extraction | `pdfplumber`, `python-docx` |
| Keyword/skill taxonomy | Curated JSON list, or ESCO/LinkedIn skills datasets |
| NLP (noun phrases, entities) | `spaCy` |
| Fuzzy matching | `rapidfuzz` |
| Semantic similarity (optional upgrade) | `sentence-transformers` (all-MiniLM-L6-v2) or embeddings API |
| Grammar check | `language_tool_python` |
| Date parsing | `dateutil` + regex |

---

## Sources Referenced
- Enhancv Resume Checker — enhancv.com/resources/resume-checker
- 1MillionResume Resume Checker — 1millionresume.com/resume-checker
- Jobscan Match Rate / Resume Scanner — jobscan.co