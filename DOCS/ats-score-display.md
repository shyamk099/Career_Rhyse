# ATS Score — Display Contract

Defines exactly what the score screen shows and how each number on it is computed.
Reference pattern: Cake.me AI Resume Checker (5-category layout: Content, Skills, Format,
Sections, Style) + Jobscan/Enhancv/1MillionResume weighting logic already validated in
`ats_algo.md` / `at_algo_v2.md`. This file does not redefine the core scoring math —
it defines the **presentation layer**: which numbers get shown, in what groups, with
what labels.

---

## 1. Screen Layout

```
┌─────────────────────────────────────────────┐
│  Overall ATS Score:  84 / 100                │
│  Rating: "Good — likely to pass ATS"         │
│  Scored against: <JD title> @ <company>      │
├─────────────────────────────────────────────┤
│  ● Content        88%   ▓▓▓▓▓▓▓▓▓░           │
│  ● Skills         76%   ▓▓▓▓▓▓▓░░░           │
│  ● Format         95%   ▓▓▓▓▓▓▓▓▓▓           │
│  ● Sections      100%   ▓▓▓▓▓▓▓▓▓▓           │
│  ● Style          82%   ▓▓▓▓▓▓▓▓░░           │
└─────────────────────────────────────────────┘
```

Each category expands into its sub-checks when tapped/clicked (see §3).

---

## 2. Category → Sub-check Mapping

This maps the 5 display categories onto the existing two-pillar scoring engine
(`ats_algo.md` §2–4), so nothing new needs to be computed — it's a regrouping
for display purposes.

| Display Category | Sub-checks shown | Source in existing engine |
|---|---|---|
| **Content** | Measurable Results, Spelling & Grammar, Action Verbs | Pillar 2: `quant_score`, `grammar_score`, `verb_score` |
| **Skills** | Hard Skills, Soft Skills, Missing Keywords count | Pillar 1: `hard_skills`, `soft_skills` match objects |
| **Format** | Date Formatting, Resume Length, Bullet Point Usage, File Type | Pillar 1: `structural_checks` subset |
| **Sections** | Required Sections Present (Contact, Experience, Education, Skills) | Pillar 1: `essential_sections` check |
| **Style** | Voice / Tone Match to JD, Buzzwords & Clichés, Repetition | Pillar 2: `repetition_score` + new `voice_match_score` (§4) |

Two sub-checks — **Action Verbs** and **Voice/Tone Match** — don't map cleanly onto
existing v1 fields, so §4 below specifies them as additions.

---

## 3. Per-Category Score Computation

```
FUNCTION build_score_display(pillar1, pillar2, structural_checks, style_checks):

    content_score = weighted_avg([
        (pillar2.quant_score,     0.45),
        (pillar2.grammar_score,   0.30),
        (pillar2.verb_score,      0.25),
    ])

    skills_score = weighted_avg([
        (pillar1.hard_skills.pct, 0.65),
        (pillar1.soft_skills.pct, 0.35),
    ])

    format_score = weighted_avg([
        (structural_checks.consistent_dates,      0.25),
        (structural_checks.resume_length_ok,      0.25),   # new check, see §4.1
        (structural_checks.bullet_usage_ok,       0.25),   # new check, see §4.2
        (structural_checks.file_format_ok,        0.25),
    ])

    sections_score = (
        count_true(structural_checks.essential_sections) /
        len(structural_checks.essential_sections)
    ) * 100

    style_score = weighted_avg([
        (style_checks.voice_match_score,   0.50),   # new, see §4.3
        (100 - style_checks.buzzword_penalty, 0.30),
        (pillar2.repetition_score,         0.20),
    ])

    overall = (
        0.30 * content_score +
        0.30 * skills_score +
        0.20 * format_score +
        0.10 * sections_score +
        0.10 * style_score
    )

    RETURN {
        "overall_score": round(overall),
        "rating": rate(overall),                  # same thresholds as ats_algo.md §5
        "categories": {
            "content":  {"score": round(content_score),  "checks": content_checks_detail},
            "skills":   {"score": round(skills_score),   "checks": skills_checks_detail},
            "format":   {"score": round(format_score),   "checks": format_checks_detail},
            "sections": {"score": round(sections_score), "checks": sections_checks_detail},
            "style":    {"score": round(style_score),    "checks": style_checks_detail},
        }
    }
```

> Note: the category weights above (30/30/20/10/10) are a starting proposal —
> tune once you have real outcome data (see §6 of `AI_Career_Copilot_Enhancements_v3.md`,
> "Career Intelligence Memory"). The underlying Pillar 1 / Pillar 2 math stays fixed
> per `at_algo_v2.md` §6 version-pinning rule; only this display-layer weighting is
> free to adjust.

---

## 4. New Sub-checks Needed (not in v1/v2, required for full Cake-style parity)

### 4.1 Resume Length Check
```
FUNCTION check_resume_length(resume_text, years_experience):
    word_count = count_words(resume_text)
    page_estimate = word_count / 500   # ~500 words/page rule of thumb

    IF years_experience <= 5:  ideal_pages = 1
    ELIF years_experience <= 12: ideal_pages = (1, 2)
    ELSE: ideal_pages = 2

    RETURN {"ok": page_estimate within ideal_pages (±0.3 tolerance), "pages": page_estimate}
```

### 4.2 Bullet Point Usage Check
```
FUNCTION check_bullet_usage(resume_text):
    experience_sections = extract_experience_blocks(resume_text)
    paragraph_style_blocks = [b for b in experience_sections if not uses_bullets(b)]
    RETURN {"ok": len(paragraph_style_blocks) == 0, "flagged_blocks": paragraph_style_blocks}
```

### 4.3 Voice / Tone Match Check
```
FUNCTION check_voice_match(resume_text, jd_text):
    resume_tone = classify_tone(resume_text)   # e.g. "results-driven", "task-list", "narrative"
    jd_tone     = classify_tone(jd_text)
    similarity  = tone_similarity(resume_tone, jd_tone)   # embedding cosine sim
    RETURN {"voice_match_score": similarity * 100, "resume_tone": resume_tone, "jd_tone": jd_tone}

FUNCTION detect_buzzwords_cliches(resume_text):
    cliche_list = ["team player", "hard worker", "detail-oriented", "go-getter",
                   "results-driven", "think outside the box", "synergy"]
    hits = [c for c in cliche_list if c in resume_text.lower()]
    RETURN {"buzzword_penalty": min(len(hits) * 4, 20), "flagged_phrases": hits}
```

---

## 5. Output JSON Contract (what the frontend consumes)

```json
{
  "overall_score": 84,
  "rating": "Good — likely to pass ATS",
  "scored_against": { "jd_title": "Data Engineer", "company": "Acme Corp" },
  "score_version": "v2.0",
  "categories": {
    "content": {
      "score": 88,
      "checks": {
        "measurable_results": { "ok": true,  "detail": "9/12 bullets quantified" },
        "spelling_grammar":   { "ok": true,  "issues": [] },
        "action_verbs":       { "ok": false, "detail": "3 bullets start with weak phrasing" }
      }
    },
    "skills": {
      "score": 76,
      "checks": {
        "hard_skills": { "matched": ["Python","Spark","AWS"], "missing": ["MongoDB","Java"] },
        "soft_skills": { "matched": ["Leadership"], "missing": ["Stakeholder Management"] }
      }
    },
    "format": {
      "score": 95,
      "checks": {
        "date_formatting": { "ok": true },
        "resume_length":   { "ok": true, "pages": 1.1 },
        "bullet_points":   { "ok": true },
        "file_type":       { "ok": true, "detected": "pdf" }
      }
    },
    "sections": {
      "score": 100,
      "checks": { "contact": true, "experience": true, "education": true, "skills": true }
    },
    "style": {
      "score": 82,
      "checks": {
        "voice_match":        { "score": 78 },
        "buzzwords_cliches":  { "flagged": ["team player"] },
        "repetition":         { "score": 90 }
      }
    }
  },
  "disclaimer": "AI suggestions can make mistakes. Please review before applying."
}
```

> The closing disclaimer line is carried over deliberately — it's standard practice
> across Cake.me, Jobscan, and Enhancv, and worth keeping for the same reason: score
> ≠ guaranteed interview, and AI extraction can misparse edge-case formatting.

---

## 6. Display Rules

- **Color coding:** ≥80 green, 60–79 amber, <60 red — applied per-category, not just overall.
- **Overall score is never shown without at least one category breakdown visible** —
  a bare number with no explanation is the #1 complaint about competitor tools.
- **Missing keywords are always clickable** → deep-links into the gap report
  (`resume-jd-gap-report.md`) for that specific keyword's evidence/suggestion.
- **Re-score after edit** must reuse the same `score_version` (per `at_algo_v2.md` §1)
  so before/after is a valid comparison, not noise from a changed algorithm.
