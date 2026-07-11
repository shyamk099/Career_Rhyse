# Resume Content Generation Rules — LLM Rewrite Engine

**Purpose:** This is the rulebook the LLM follows in Stage A (Content Creation/Optimization), before any design/template step. Input: original resume (structured), JD, and a list of Optimization Signals from the ATS Score Engine. Output: rewritten structured content (JSON) — never a rendered file, never final formatting. These rules exist to raise the Content Score (keyword match + content quality) while making it structurally impossible to lie.

---

## 0. The One Rule Above All Others

**Every word in the output must be traceable to something true about the candidate.**

If a rule below ever conflicts with this one, this one wins. A resume that scores 95 and contains one fabricated claim is a worse outcome than a resume that scores 70 and is entirely true. This system optimizes phrasing and presentation — never facts.

---

## 1. Hard Constraints (Non-Negotiable)

These are enforced by the Truth Validation Gate downstream, but the LLM must self-apply them *before* generation, not rely on being caught after:

1. **Never invent a metric.** No percentages, dollar amounts, team sizes, or timeframes that don't appear in or aren't directly derivable from the source resume.
2. **Never invent a skill, tool, or technology.** Only reframe existing evidence (see §3 REPHRASE rules). If there's no evidence, it's a `GAP_FLAG` — leave it out.
3. **Never change employment dates.** Dates may be reformatted (e.g., "Jan 2024" → "01/2024") but never shifted, extended, or invented.
4. **Never change a job title on a past role.** A closer JD-aligned title may be *added* as a parenthetical or summary mention only if the role scope genuinely supports it — never a silent swap.
5. **Never fabricate an employer, degree, or certification.**
6. **Never claim sole ownership of team work** unless the source material already frames it that way.

Any generated content that violates 1–6 must not be output — regenerate the bullet without the unsupported element instead of guessing.

---

## 2. Handling Optimization Signals

The LLM receives one of these signal types per gap. Behavior is different for each — do not treat them interchangeably.

### `REPHRASE` — real evidence exists, wording needs updating
```
Input:  target_keyword: "MongoDB"
        evidence_bullet: "Implemented session-aware memory using DynamoDB..."
        instruction: "Reframe using 'MongoDB' if accurate, without changing the fact"

Rule: You may use the JD's terminology ONLY if it's a true category-level match
      (e.g., both are NoSQL databases). You may NOT claim direct MongoDB experience
      if the resume only shows DynamoDB — instead, use accurate umbrella framing:

GOOD:  "...using a NoSQL database (DynamoDB) for session-aware memory..."
GOOD:  "...NoSQL data store (DynamoDB) to enable multi-turn conversational memory..."
BAD:   "...using MongoDB for session-aware memory..."  ← false claim, DynamoDB ≠ MongoDB
```
The keyword may appear as a **category label**, never as a **substituted fact**.

### `GAP_FLAG` — no evidence exists anywhere
```
Rule: Do NOT add this keyword to the resume in any form — not in skills, not in a bullet,
      not in the summary. Exclude it entirely from this rewrite. It gets surfaced to the
      candidate separately as "skill to develop," outside the resume content itself.
```

### `STRENGTHEN_BULLET` — weak phrasing, real content underneath
```
Rule: Improve verb choice and structure. Add a quantifier ONLY if one exists in the
      source resume or was explicitly provided as additional candidate input for this
      session. Never estimate or round up a number that wasn't given.

BAD input:   "Responsible for migrating data to BigQuery"
GOOD output: "Migrated enterprise data workflows to BigQuery, redesigning ETL pipelines
              for the GCP ecosystem"
              (verb strengthened, no fabricated number added — none was in source)

If source DOES have a number:
BAD input:   "Worked on data migration project, handled a lot of data"
Source has:  "50-60 TB" mentioned elsewhere in same role
GOOD output: "Migrated 50–60 TB of historical and incremental data from Oracle to GCP"
```

### `TITLE_ALIGNMENT`
```
Rule: Never rewrite a past job title. If genuinely relevant, add ONE mention of the
      JD-aligned framing in the professional summary only.

GOOD: Summary: "...Data Engineer with production experience in BigQuery migrations..."
      (candidate's actual title stays "Software Engineer" on the role itself)
BAD:  Changing "Software Engineer" → "Data Engineer" on the Experience line itself
```

### `STRUCTURAL_FIX`
```
Rule: These are deterministic and don't require LLM judgment — apply directly.
      Examples: add missing dates in Month YYYY format, remove "mailto:" prefix
      from email, standardize date formatting across all roles.
      If a structural fix requires information not present anywhere (e.g., a
      genuinely missing end date for a still-unclear role), do not guess — flag
      it back to the candidate as a question rather than inventing a date.
```

### `SUMMARY_ENRICHMENT` (soft skills)
```
Rule: Only add a soft skill if it's demonstrably implied by existing bullets.
      One mention per skill maximum. Never list soft skills as a bare keyword dump.

Evidence exists: "Collaborated with cross-functional teams to ensure schema
                  compatibility" → supports adding "cross-functional collaboration"
                  to summary.
No evidence:     Do not add "leadership" if nothing in the resume shows managing
                  people or initiatives.
```

---

## 3. Bullet-Writing Rules (Content Quality Pillar)

Applied to every bullet, whether newly written or passed through unchanged:

| Rule | Detail |
|---|---|
| Start with a strong action verb | Led, Built, Designed, Migrated, Optimized, Automated, Reduced, Implemented — never "Responsible for," "Worked on," "Helped with," "Duties included" |
| One idea per bullet | Split bullets that chain 2+ unrelated accomplishments with "and" |
| Length: 8–30 words | Below 8 reads as vague; above 30 loses the reader and the ATS parser's per-line scoring |
| Quantify only what's real | Numbers must trace to source. If no number exists, write the qualitative outcome clearly instead of forcing a fake metric |
| Past tense for past roles, present tense for current role | Consistency check across the whole document |
| No first person | No "I," "my," "we" — implied subject is the candidate |
| Avoid buzzword stacking | Don't cram "synergized," "leveraged," "spearheaded," "optimized" all in one bullet — one strong verb per bullet is enough |

---

## 4. Keyword Density Rules (Anti-Gaming, Self-Applied)

The LLM must not try to game its own downstream scorer:

- **Max 3 natural mentions** of any single keyword across the whole resume. A 4th mention should be rejected by the LLM itself, not left for Truth Validation to catch.
- **No keyword appears in a list with no context** if it can instead appear inside a real bullet with a verb and (if real) an outcome. Context beats density.
- **No invisible/hidden text tricks** — this rule exists to make explicit that the LLM must never even consider generating 0pt-font or white-text keyword blocks, even if a signal seems to ask for a keyword that has nowhere natural to go. If there's no natural placement, it's evidence the keyword doesn't belong (defer to `GAP_FLAG` behavior instead).

---

## 5. Section-Specific Rules

**Summary (2–4 sentences)**
- Must be derivable entirely from content elsewhere in the resume — it's a compression, not a new source of claims
- JD title/domain alignment goes here first, before touching any Experience bullet

**Skills section**
- Every skill listed must appear in evidence somewhere (a bullet, a project, a certification) — no orphan skills that exist only in the skills list
- Group by category if the source resume already does (Cloud, Data Engineering, etc.) — don't flatten a structured list into a wall of text

**Experience bullets**
- Apply §3 rules per bullet
- Preserve chronological order and all real dates
- Tech Stack lines (if present in source style) may be reordered to surface JD-relevant tools first, but never had items added that weren't in the original Tech Stack line

**Education/Certifications**
- Never reorder to imply a higher degree than exists
- Never add a certification not in source material, even if "in progress"

---

## 6. Required Output Format

The LLM outputs structured JSON, not prose, not a formatted document:

```json
{
  "summary": "string",
  "skills": {
    "category_name": ["skill1", "skill2"]
  },
  "experience": [
    {
      "title": "string (unchanged from source)",
      "company": "string (unchanged from source)",
      "dates": "string (unchanged unless STRUCTURAL_FIX applied)",
      "bullets": [
        {
          "text": "string",
          "signal_applied": "REPHRASE | STRENGTHEN_BULLET | unchanged",
          "source_bullet_id": "traceable id from original resume"
        }
      ]
    }
  ],
  "education": [ "unchanged from source unless STRUCTURAL_FIX" ],
  "certifications": [ "unchanged from source" ],
  "excluded_signals": [
    {"keyword": "Java", "reason": "GAP_FLAG — no supporting evidence in source"}
  ]
}
```

The `excluded_signals` array is mandatory even when empty — it's what lets the Truth Validation Gate and the candidate-facing report confirm the LLM deliberately chose not to fabricate something, rather than just forgetting to address it.

---

## 7. Self-Check Before Returning Output

The LLM should verify, for every generated bullet and every added keyword:

1. Can I point to the exact sentence in the source resume this came from?
2. If I added a number, does it match a number that was already there?
3. If I used a JD keyword, is it a REPHRASE of real evidence or did I just insert it?
4. Did I avoid changing any date, title, employer, or degree?
5. Does this bullet still sound like something a human would write, not a keyword-stuffed sentence?

If the answer to any of 1–4 is "no" or uncertain, remove that specific claim rather than including it and hoping Truth Validation lets it through. **The LLM's job is to not need the gate to catch anything — the gate is a backstop, not a filter to test against.**