# Skill Gap Remediation Engine — Prep Plan Generator

**Purpose:** Every `GAP_FLAG` signal represents a skill the JD wants that the candidate genuinely doesn't have evidence for. Instead of the LLM fabricating it on the resume (blocked by Truth Validation), this engine converts each gap into a real, structured learning plan — so the candidate can close the gap for real, then legitimately update their resume afterward.

```
GAP_FLAG signals (from Optimization Signal Layer)
         ↓
Skill Gap Remediation Engine
         ↓
Prep Plan (per skill, prioritized by JD weight)
         ↓
Candidate completes plan → produces real project/evidence
         ↓
Re-run ATS Engine with new evidence → GAP_FLAG becomes REPHRASE-eligible
```

This closes the loop honestly: the resume never lies, but the candidate has a concrete path to make the resume true.

---

## 1. Trigger Condition

This engine runs **only** on signals of `type: GAP_FLAG` from the Optimization Signal Layer — never on `REPHRASE` (those already have evidence and don't need a learning plan). Input per gap:

```json
{
  "type": "GAP_FLAG",
  "target_keyword": "Snowflake",
  "weight": 2.0,
  "jd_context": "Hands-on experience with BigQuery and designing/maintaining scalable data lake architectures",
  "candidate_adjacent_experience": ["BigQuery", "Redshift", "Delta Lake", "PySpark"]
}
```

---

## 2. Plan Generation Algorithm

```
FUNCTION generate_remediation_plan(gap_flags, resume_structured):

    plans = []

    FOR gap IN sort_by_weight_desc(gap_flags):

        adjacent = find_closest_adjacent_skill(gap.target_keyword, resume_structured)
        # e.g. Snowflake gap + candidate already knows BigQuery/Redshift
        # → transfer-learning plan, not a from-scratch plan

        plan = {
            "skill": gap.target_keyword,
            "priority": gap.weight,               # higher JD weight = tackle first
            "transfer_basis": adjacent,             # what existing knowledge speeds this up
            "phases": build_phased_plan(gap.target_keyword, adjacent),
            "capstone_project": design_capstone(gap.target_keyword, resume_structured),
            "resume_update_instruction": (
                f"Once capstone is complete, this becomes a REPHRASE-eligible "
                f"signal — re-run the ATS Engine to pick it up legitimately."
            )
        }
        plans.append(plan)

    RETURN plans   # cap at 2-3 skills per plan — don't overload the candidate
```

**Why prioritize by weight and cap at 2–3 skills:** trying to learn many tools at once produces shallow, unconvincing projects. Better to genuinely close the highest-impact gaps than superficially touch everything.

---

## 3. Phased Plan Structure (Template)

Every plan follows the same shape — the content changes per skill, the shape doesn't. Duration/pacing is handled by your product's existing scheduling logic; this engine only defines the phase content and sequencing.

```
FUNCTION build_phased_plan(skill, adjacent_experience):
    RETURN {
        "phase_1_fundamentals": "Core concepts + environment setup",
        "phase_2_hands_on": "Core hands-on skill building",
        "phase_3_capstone": "Build the capstone project",
        "phase_4_evidence": "Polish, document, and extract resume-ready evidence"
    }
```

### Example — Snowflake (weight 2.0, adjacent: BigQuery, Redshift, Delta Lake)

**Phase 1 — Fundamentals + Setup**
- Create a free Snowflake trial account
- Learn Snowflake's architecture: virtual warehouses, micro-partitions, zero-copy cloning — explicitly compare each to the BigQuery/Redshift concept the candidate already knows (this is the transfer-learning shortcut)
- Load a public dataset (e.g., a Kaggle CSV) into Snowflake using `COPY INTO`

**Phase 2 — Core Skills**
- Practice SQL specific to Snowflake: `QUALIFY`, time travel (`AT`/`BEFORE`), streams & tasks
- Set up role-based access control and a basic data-sharing scenario
- Compare query performance/cost model against BigQuery — write this comparison down, it becomes genuine talking-point material for interviews

**Phase 3 — Capstone Project**
- Build a small end-to-end pipeline: ingest data (S3 or GCS) → transform in Snowflake → expose via a simple dashboard (reuse candidate's existing Power BI experience from HarrysInc project)
- This mirrors the candidate's real prior project pattern (medallion architecture), just on a new warehouse — genuinely transferable, not busywork

**Phase 4 — Documentation + Resume-Ready Evidence**
- Write a short README documenting the architecture and decisions made
- Push to GitHub — this becomes the `evidence_bullet` the Truth Validation Gate needs to approve a future REPHRASE signal
- Draft the actual resume bullet now that it's true, e.g.:
  *"Built a cloud data pipeline using Snowflake, ingesting and transforming data from S3 into query-optimized tables, extending prior BigQuery/Redshift warehousing experience"*

---

## 4. Capstone Project Design Rules

The capstone must satisfy all of these, or it doesn't produce resume-credible evidence:

| Rule | Why |
|---|---|
| Reuses a pattern from the candidate's real past work | Makes the new skill demonstrably additive, not a random toy project — mirrors medallion architecture / pipeline style already on resume |
| Has a public artifact (GitHub repo, deployed demo) | Recruiter or interviewer can actually verify it — same spirit as Truth Validation, applied to the real world |
| Produces at least one quantifiable outcome | Needed later for the Content Quality pillar — no fake metrics, but a real project can generate a real one: rows processed, query time, cost comparison |
| Scoped to be finishable, not open-ended | Better to finish one strong project than abandon two — keep it tight enough to actually complete |

---

## 5. Output Contract

```json
{
  "remediation_plans": [
    {
      "skill": "Snowflake",
      "priority_weight": 2.0,
      "transfer_basis": ["BigQuery", "Redshift", "Delta Lake"],
      "phases": {
        "phase_1_fundamentals": "...",
        "phase_2_hands_on": "...",
        "phase_3_capstone": "...",
        "phase_4_evidence": "..."
      },
      "capstone_project": {
        "description": "...",
        "reused_pattern_from": "HarrysInc medallion architecture project",
        "deliverable": "GitHub repo + README"
      },
      "draft_resume_bullet_after_completion": "string — pre-written, held until real evidence exists"
    }
  ],
  "note": "Draft bullets are NOT added to the resume now. They activate only after the candidate confirms the capstone is complete, which converts this GAP_FLAG into a REPHRASE signal with real evidence."
}
```

---

## 6. Integration Point with the Rest of the System

- This engine runs **once**, after the initial ATS Score Engine pass identifies `GAP_FLAG`s — it's a side output alongside the resume rewrite, not part of the 3-iteration convergence loop.
- The `draft_resume_bullet_after_completion` field is **held in escrow** — it must never be inserted into the live resume by the LLM Rewrite Engine. It only becomes usable once the candidate confirms completion (a manual confirmation step, or a future re-scan that detects the new GitHub evidence).
- This is what makes the whole system trustworthy end-to-end: gaps aren't hidden, they're handed back to the candidate as a concrete, honest next step.

---

## Open Question for You

Right now step 3 ("candidate confirms completion") is a manual trigger. Do you want:
1. **Manual only** — candidate just tells the app "I finished this," and it unlocks the bullet
2. **Verified** — the app actually checks the GitHub repo exists / re-scans an updated resume the candidate uploads with the new project added

Verified is more trustworthy but is real scope (needs a GitHub API check or a re-parse step). Let me know which you want and I'll adjust the integration section.