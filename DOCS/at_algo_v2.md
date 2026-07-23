# ATS Engine v2 — Score + Optimization Contract

**What changed from v1:** v1 could only *measure* a resume. It returned a score and a list of problems, but nothing an LLM could reliably act on. v2 adds one new layer — the **Optimization Signal Layer** — that converts every score component into a structured, machine-actionable instruction, plus a **Truth Validation** guardrail so the LLM rewrite step can only rephrase/surface real experience, never invent it. The scoring math from v1 (Pillar 1 + Pillar 2) is unchanged; this document only adds what sits *around* it.

```
Resume + JD → Parser → Knowledge Extraction → ATS SCORE ENGINE → Optimization Signal Layer
                                                                         ↓
                                                            LLM Resume Rewrite Engine
                                                                         ↓
                                                              Truth Validation Gate
                                                                         ↓
                                                             Diff Engine (old vs new)
                                                                         ↓
                                                        ATS SCORE ENGINE (re-run, same version)
                                                                         ↓
                                                          Converged? → Final Resume
                                                                     → else loop (max 3x)
```

---

## 1. Core Principle: One Score Function, Two Callers

The scorer is called **twice** in this flow — once to diagnose the original resume, once to validate the rewritten one. For the before/after comparison to mean anything, both calls must:

- Use the **same pinned weight version** (see §6)
- Be **deterministic** — same input → same output, no randomness
- Run against the **same JD**

This is the single most important engineering rule in this whole system. If the Optimization Engine and the Validation step ever call different weight versions, the "score went up" claim becomes meaningless.

---

## 2. Score Engine (unchanged from v1, summarized)

```
FINAL_SCORE = 0.6 × ATS_Compatibility_Score + 0.4 × Content_Quality_Score

ATS_Compatibility_Score = 0.80 × keyword_score + 0.20 × structural_score
  keyword_score = 0.35×hard_skills + 0.15×title + 0.10×soft_skills 
                 + 0.10×education + 0.10×other_keywords   (normalized /0.80)

Content_Quality_Score = 0.30×quantified_impact + 0.20×action_verbs 
                       + 0.15×bullet_quality + 0.10×repetition 
                       + 0.15×grammar + 0.10×red_flags
```

Full pseudocode for each sub-function is unchanged from the v1 spec — see Sections 3–4 there. v2 doesn't touch the math. It changes **what happens with the output**.

---

## 3. NEW: Optimization Signal Layer

This is the missing piece. Instead of the scorer just returning numbers, every deficiency becomes a **typed instruction object** the LLM rewrite step can execute directly.

```
FUNCTION generate_optimization_signals(pillar1, pillar2, resume_structured, jd_structured):

    signals = []

    # --- From missing hard skills ---
    FOR kw IN pillar1.hard_skills.missing:
        evidence = find_related_experience(resume_structured, kw)
        # e.g. JD wants "MongoDB", resume has "DynamoDB" → NoSQL experience exists,
        # just needs correct terminology, not fabrication
        IF evidence:
            signals.append({
                "type": "REPHRASE",
                "target_keyword": kw,
                "instruction": f"Resume already demonstrates related experience "
                                f"({evidence.source_bullet}). Reframe using the "
                                f"term '{kw}' if accurate, without changing the underlying fact.",
                "evidence_bullet_id": evidence.bullet_id,
                "confidence": "high"
            })
        ELSE:
            signals.append({
                "type": "GAP_FLAG",
                "target_keyword": kw,
                "instruction": f"No evidence of '{kw}' anywhere in resume. "
                                f"Do NOT add this keyword — flag as a genuine skill gap "
                                f"for the candidate to address separately (course, project, etc.).",
                "confidence": "n/a"
            })

    # --- From weak bullets (no quantification) ---
    FOR bullet IN pillar2.weak_bullets:
        signals.append({
            "type": "STRENGTHEN_BULLET",
            "bullet_id": bullet.id,
            "original": bullet.text,
            "instruction": "Rewrite using a strong action verb and, if a metric exists "
                            "elsewhere in source material, quantify the impact. "
                            "Do not invent a number that isn't grounded in provided context.",
            "missing_elements": bullet.missing_elements   # e.g. ["action_verb","metric"]
        })

    # --- From title mismatch ---
    IF pillar1.title_match_pct < 70:
        signals.append({
            "type": "TITLE_ALIGNMENT",
            "jd_title": jd_structured.title,
            "resume_titles": resume_structured.titles,
            "instruction": "Do not fabricate a title change on past roles. Instead, "
                            "consider adding the JD title as a parenthetical alias only "
                            "if role scope genuinely matches (e.g. 'Software Engineer "
                            "(Data Engineering focus)'), or surface it once in the summary."
        })

    # --- From structural issues ---
    FOR issue IN pillar1.structural_issues:
        signals.append({
            "type": "STRUCTURAL_FIX",
            "issue": issue,
            "instruction": STRUCTURAL_FIX_LIBRARY[issue]   # deterministic, no LLM judgment needed
            # e.g. "consistent_dates" → "Add Month/Year – Month/Year to every role"
        })

    # --- From soft-skill gaps ---
    FOR skill IN pillar1.soft_skills.missing:
        signals.append({
            "type": "SUMMARY_ENRICHMENT",
            "target_keyword": skill,
            "instruction": f"If genuinely demonstrated in bullets (e.g. cross-team work "
                            f"implies collaboration), surface '{skill}' once in the summary. "
                            f"Never list soft skills as a bare keyword dump."
        })

    RETURN prioritize_by_score_impact(signals)   # sorted by weight × gap size
```

**Why the `REPHRASE` vs `GAP_FLAG` distinction matters:** this is the core anti-hallucination mechanism. The signal layer never tells the LLM "add MongoDB" — it either finds real adjacent evidence and asks for *rephrasing*, or it explicitly marks the keyword as a genuine gap that must NOT be papered over. This is what stops the rewrite engine from inventing skills.

---

## 4. Truth Validation Gate

Sits between the LLM Rewrite Engine and the Diff Engine. Nothing reaches the final resume without passing this.

```
FUNCTION truth_validate(original_resume, rewritten_resume, optimization_signals):

    violations = []

    FOR each new/changed claim IN rewritten_resume:
        source = trace_to_source(claim, original_resume, optimization_signals)

        IF source is None:
            violations.append({
                "claim": claim,
                "issue": "UNSOURCED — no basis in original resume or approved signal",
                "severity": "BLOCKING"
            })

        ELIF claim.type == "metric" AND source.metric != claim.metric:
            violations.append({
                "claim": claim,
                "issue": f"Metric changed from '{source.metric}' to '{claim.metric}' "
                          "without justification",
                "severity": "BLOCKING"
            })

        ELIF claim.type == "skill" AND source.signal_type == "GAP_FLAG":
            violations.append({
                "claim": claim,
                "issue": "Added a keyword explicitly marked as unverified gap",
                "severity": "BLOCKING"
            })

        ELIF claim.type == "date" AND not date_consistent(claim, original_resume):
            violations.append({
                "claim": claim,
                "issue": "Date changed or newly invented",
                "severity": "BLOCKING"
            })

    IF any(v.severity == "BLOCKING" for v in violations):
        RETURN {"status": "REJECTED", "violations": violations}
        # → send back to LLM Rewrite Engine with violations as correction instructions
    ELSE:
        RETURN {"status": "APPROVED"}
```

This gate is non-negotiable and rule-based (not another LLM call) wherever possible — deterministic checks on dates, numbers, and keyword provenance are cheap and catch the most damaging failure mode (a resume that scores well but lies).

---

## 5. Diff Engine + Explainability

```
FUNCTION generate_diff_report(original, rewritten, signals_applied):
    RETURN {
        "bullets_changed": [{"before": ..., "after": ..., "reason": signal.instruction} 
                             for each changed bullet],
        "keywords_added": [{"keyword": kw, "evidence_bullet": ..., "type": "REPHRASE"} 
                            for kw in applied_rephrase_signals],
        "keywords_flagged_not_added": [gap.keyword for gap in gap_flags],
        "structural_fixes_applied": [...],
        "score_before": pillar_scores_before,
        "score_after": pillar_scores_after,
        "score_delta": score_after - score_before
    }
```

This is what gets shown to the user — not just "your score went from 72 to 84" but *exactly which bullet changed, why, and what evidence justified it*. This also doubles as an audit trail if a hiring manager ever asks the candidate to explain a bullet.

---

## 6. Convergence Loop & Version Pinning

```
FUNCTION optimize_resume(resume, jd, max_iterations=3):

    SCORE_VERSION = "v2.0"   # pinned — never changes mid-loop

    current = resume
    history = []

    FOR i in range(max_iterations):
        score = calculate_final_ats_score(current, jd, version=SCORE_VERSION)
        signals = generate_optimization_signals(score.pillar1, score.pillar2, ...)

        IF score.overall_score >= 80 OR len(signals) == 0:
            BREAK   # converged — good enough, stop

        rewritten = llm_rewrite(current, signals)
        validation = truth_validate(current, rewritten, signals)

        IF validation.status == "REJECTED":
            rewritten = llm_rewrite(current, signals + validation.violations)  # one correction pass
            validation = truth_validate(current, rewritten, signals)
            IF validation.status == "REJECTED":
                BREAK   # don't loop forever on a stuck rewrite — surface to human review

        new_score = calculate_final_ats_score(rewritten, jd, version=SCORE_VERSION)

        IF new_score.overall_score <= score.overall_score:
            BREAK   # rewrite didn't help — stop rather than degrade further

        history.append(generate_diff_report(current, rewritten, signals))
        current = rewritten

    RETURN {
        "final_resume": current,
        "final_score": new_score,
        "iterations": len(history),
        "diff_history": history
    }
```

Three stop conditions matter here, each preventing a different failure mode:
1. **Score ≥ 80 or no signals left** → normal success exit
2. **Truth validation fails twice in a row** → don't let the LLM keep guessing; escalate to human review instead of silently degrading trust
3. **New score ≤ old score** → the rewrite made things worse (this catches over-optimization / keyword stuffing side effects) — roll back, stop

---

## 7. Full Output Contract (what every consumer of this engine gets)

```json
{
  "score_version": "v2.0",
  "overall_score": 84,
  "rating": "Good — likely to pass ATS",
  "pillar_scores": {
    "ats_compatibility": 82,
    "content_quality": 87
  },
  "optimization_signals": [
    {"type": "REPHRASE", "target_keyword": "MongoDB", "confidence": "high", "evidence_bullet_id": "b7"},
    {"type": "GAP_FLAG", "target_keyword": "Java", "confidence": "n/a"}
  ],
  "diff_report": { "...": "as defined in §5" },
  "truth_validation": {"status": "APPROVED", "violations": []},
  "top_missing_keywords": ["Java"],
  "iterations_used": 2
}
```

This single JSON contract is what the Optimization Engine, ATS Validation stage, and Recruiter Validation stage from your pipeline diagram all consume — they don't each re-derive it independently.

---

## 8. Anti-Gaming Safeguards (carried over + tightened)

- Cap score contribution of any repeated keyword after ~3 natural mentions
- Detect and **reject** (not just flag) hidden-text tricks: 0pt font, white-on-white, alt-text stuffing
- `GAP_FLAG` signals are permanent for a given resume+JD pair until real evidence is added — the LLM cannot re-attempt adding a flagged keyword in a later iteration without new source material
- Truth Validation (§4) is the hard backstop: even if the Optimization Signal Layer or LLM makes a mistake, nothing false reaches the final resume

---

## 9. What Stayed the Same vs What's New

| | v1 | v2 |
|---|---|---|
| Scoring math | ✅ | ✅ unchanged |
| Resume-only / Resume+JD modes | ✅ | ✅ unchanged |
| Structural + content checks | ✅ | ✅ unchanged |
| Machine-readable gap output | ❌ (just text) | ✅ Optimization Signal Layer |
| Rewrite-safe (no hallucination) | ❌ | ✅ Truth Validation Gate |
| Explainable before/after | ❌ | ✅ Diff Engine |
| Closed-loop re-scoring | ❌ | ✅ Convergence Loop with version pinning |