# Resume × JD Gap Report — Algorithm & Display Contract

This is the **detailed report** a user opens after seeing their score — it answers
"what exactly is missing, and why does it matter for *this* job." It builds directly
on the Optimization Signal Layer and Truth Validation Gate already specified in
`at_algo_v2.md`, so the report can never fabricate a skill/claim the resume doesn't
actually support — it only ever surfaces real gaps or real (rephrasable) evidence.

Score computation itself is NOT redefined here — see `ats_algo.md` (core math) and
`ats-score-display.md` (score screen). This file is the gap/explanation layer only.

---

## 1. Report Structure (top to bottom)

```
1. Match Summary          — one-line overview + match %
2. Missing Must-Haves     — hard blockers, ranked by importance
3. Missing Nice-to-Haves  — preferred/bonus items
4. Partial Matches        — "you have X, JD wants Y" rephrase opportunities
5. Section-by-Section JD Alignment
6. Resume Red Flags       — independent of JD (gaps, inconsistent dates, etc.)
7. Prioritized Action List — sorted by score-impact
```

---

## 2. Step A — Classify Every JD Requirement

Before comparing to the resume, every requirement pulled from the JD must be
classified — not just extracted as a flat keyword list (this is the upgrade
`AI_Career_Copilot_Enhancements_v3.md` #2 calls for: a Job Intelligence layer,
not just keyword extraction).

```
FUNCTION classify_jd_requirements(jd_text):

    requirements = extract_all_requirements(jd_text)   # hard skills, soft skills,
                                                         # tools, certs, years-of-exp,
                                                         # domain knowledge, leadership signals

    FOR req IN requirements:
        req.category = one_of(["must_have", "preferred", "optional", "implied"])
                        # "must_have"  → in Requirements/Required Qualifications section
                        # "preferred"  → in Nice-to-have/Preferred/Bonus section
                        # "implied"    → inferable but not explicitly listed
                        #                (e.g. "manage a team of 5" implies leadership)
        req.weight    = { "must_have": 2.0, "preferred": 1.0, "optional": 0.5, "implied": 0.75 }[req.category]
        req.type      = one_of(["hard_skill","soft_skill","tool","certification",
                                 "years_experience","domain_knowledge","leadership_signal"])

    RETURN sort_by_weight_desc(requirements)
```

---

## 3. Step B — Match Each Requirement Against the Resume

This reuses the `REPHRASE` vs `GAP_FLAG` distinction from `at_algo_v2.md` §3 —
it's the correct anti-hallucination pattern and should not be duplicated with
different logic here.

```
FUNCTION build_gap_report(resume_structured, jd_requirements):

    missing_must_have   = []
    missing_preferred   = []
    partial_matches     = []
    confirmed_matches   = []

    FOR req IN jd_requirements:
        match = find_in_resume(resume_structured, req)

        IF match.exact:
            confirmed_matches.append({ "requirement": req, "found_in": match.bullet_id })

        ELIF match.adjacent_evidence:
            # e.g. JD wants "MongoDB", resume shows "DynamoDB" / general NoSQL work
            partial_matches.append({
                "requirement": req,
                "resume_evidence": match.adjacent_evidence,
                "evidence_bullet_id": match.bullet_id,
                "suggestion": f"Resume shows {match.adjacent_evidence.skill} — "
                              f"consider reframing as '{req.name}' only if accurate.",
                "signal_type": "REPHRASE"
            })

        ELSE:
            entry = {
                "requirement": req.name,
                "category": req.category,
                "type": req.type,
                "importance_weight": req.weight,
                "signal_type": "GAP_FLAG",
                "note": "No evidence in resume. Do not fabricate — this is a real gap."
            }
            IF req.category == "must_have":
                missing_must_have.append(entry)
            ELSE:
                missing_preferred.append(entry)

    RETURN {
        "missing_must_have": sort_by_weight_desc(missing_must_have),
        "missing_preferred": sort_by_weight_desc(missing_preferred),
        "partial_matches":   partial_matches,
        "confirmed_matches": confirmed_matches
    }
```

---

## 4. Step C — Section-by-Section JD Alignment

Goes beyond keyword presence: checks whether the resume's *structure* answers
what the JD is actually asking for (this is the "Hiring Manager" lens from
`AI_Career_Copilot_Enhancements_v3.md` #5, simplified into a deterministic check).

```
FUNCTION section_alignment(resume_structured, jd_structured):

    checks = {
        "seniority_match": compare_seniority(
            resume_structured.inferred_seniority, jd_structured.seniority_level
        ),
        "title_alignment": {
            "resume_titles": resume_structured.titles,
            "jd_title": jd_structured.title,
            "match_pct": title_similarity(...)   # reuse ats_algo.md §3.2
        },
        "years_experience": {
            "resume_years": resume_structured.total_years_relevant_exp,
            "jd_requires": jd_structured.years_required,
            "meets_bar": resume_years >= jd_requires
        },
        "domain_experience": compare_domain(
            resume_structured.industries, jd_structured.industry
        ),
        "leadership_scope": compare_leadership_signals(
            resume_structured.leadership_evidence, jd_structured.leadership_signals
        )
    }
    RETURN checks
```

---

## 5. Step D — Red Flags (JD-independent)

These surface regardless of which job the resume is being matched to — pulled
from Pillar 2 red-flag checks in `ats_algo.md` §4.2, shown here in report form
rather than as a raw penalty number.

```
FUNCTION red_flag_report(resume_text):
    RETURN {
        "employment_gaps":   detect_employment_gaps(resume_text),        # >6mo unexplained
        "date_inconsistencies": check_date_logic(resume_text),
        "keyword_stuffing":  detect_keyword_stuffing(resume_text),
        "unexplained_short_stints": detect_job_hopping_pattern(resume_text)  # new: <1yr roles, no context
    }
```

---

## 6. Step E — Prioritized Action List

The single most important part of the report — turns everything above into an
ordered to-do list, reusing `prioritize_by_score_impact` from `at_algo_v2.md` §3.

```
FUNCTION build_action_list(gap_report, alignment_checks, red_flags):

    actions = []

    FOR item IN gap_report.missing_must_have:
        actions.append({ "priority": "critical", "action": f"Address gap: {item.requirement}",
                          "est_score_impact": estimate_impact(item.importance_weight) })

    FOR item IN gap_report.partial_matches:
        actions.append({ "priority": "high", "action": item.suggestion,
                          "est_score_impact": estimate_impact(item.requirement.weight * 0.7) })

    IF alignment_checks.title_alignment.match_pct < 70:
        actions.append({ "priority": "medium",
                          "action": "Add JD title as parenthetical alias if scope genuinely matches" })

    FOR flag IN red_flags.employment_gaps:
        actions.append({ "priority": "medium", "action": f"Add context for gap: {flag.period}" })

    RETURN sort_by(actions, ["priority", "est_score_impact"], desc=True)
```

---

## 7. Full Output JSON Contract

```json
{
  "match_summary": {
    "overall_match_pct": 76,
    "jd_title": "Senior Data Engineer",
    "one_liner": "Strong technical fit, missing 2 must-have tools and title alignment is weak."
  },
  "missing_must_have": [
    { "requirement": "MongoDB", "type": "hard_skill", "importance_weight": 2.0, "signal_type": "GAP_FLAG" },
    { "requirement": "5+ years leading a team", "type": "leadership_signal", "importance_weight": 2.0, "signal_type": "GAP_FLAG" }
  ],
  "missing_preferred": [
    { "requirement": "Terraform", "type": "tool", "importance_weight": 1.0, "signal_type": "GAP_FLAG" }
  ],
  "partial_matches": [
    {
      "requirement": "MongoDB",
      "resume_evidence": "DynamoDB (NoSQL)",
      "evidence_bullet_id": "b7",
      "suggestion": "Resume shows DynamoDB — consider reframing as 'MongoDB' only if accurate.",
      "signal_type": "REPHRASE"
    }
  ],
  "confirmed_matches": [
    { "requirement": "Python", "found_in": "b2" },
    { "requirement": "Apache Spark", "found_in": "b5" }
  ],
  "section_alignment": {
    "seniority_match": true,
    "title_alignment": { "resume_titles": ["Data Engineer II"], "jd_title": "Senior Data Engineer", "match_pct": 62 },
    "years_experience": { "resume_years": 6, "jd_requires": 5, "meets_bar": true },
    "domain_experience": { "match": "partial", "resume_industries": ["fintech"], "jd_industry": "healthcare" },
    "leadership_scope": { "match": false }
  },
  "red_flags": {
    "employment_gaps": [],
    "date_inconsistencies": [],
    "keyword_stuffing": false,
    "unexplained_short_stints": []
  },
  "action_list": [
    { "priority": "critical", "action": "Address gap: 5+ years leading a team", "est_score_impact": "+6-8 pts" },
    { "priority": "high", "action": "Reframe DynamoDB experience toward MongoDB terminology if accurate", "est_score_impact": "+3-4 pts" },
    { "priority": "medium", "action": "Add JD title as parenthetical alias if scope genuinely matches", "est_score_impact": "+2 pts" }
  ],
  "truth_validation_note": "All suggestions above are either confirmed resume evidence or explicitly flagged gaps. Nothing here should be added to the resume without genuine supporting experience."
}
```

---

## 8. Display Rules

- **Missing Must-Haves always render above Missing Preferred** — critical vs. nice-to-have
  should never be visually flattened into one list.
- **Every `GAP_FLAG` item shows a "Do not fabricate" micro-copy** on hover/tap — this is
  a user-trust feature, not just an internal engineering rule. Users need to see the
  tool refusing to lie on their behalf.
- **`REPHRASE` items show the evidence bullet inline** (not just a link) — the user should
  never have to hunt for why the tool thinks they have adjacent experience.
- **Action list is the default-open view**; the raw match list is one tap away, not the
  first thing shown — users want "what do I do" before "here's the full data dump."
