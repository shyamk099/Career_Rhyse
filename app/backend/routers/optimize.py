from fastapi import APIRouter, HTTPException
from models.schemas import (
    BulletDiff,
    DiffReport,
    DownloadResume,
    OptimizationSignal,
    OptimizeRequest,
    OptimizeResponse,
    ResumeExperienceEntry,
    ResumeProjectEntry,
    ResumeSection,
    TruthValidationResult,
    TruthViolation,
)
from services.groq_client import groq_chat
from services.ats_emulator import (
    emulate_ats_score,
    extract_bullets,
    generate_optimization_signals,
    generate_diff_report,
    truth_validate,
)
import re
import json

router = APIRouter()

SCORE_VERSION = "v2.0"  # pinned — same version used in both pre- and post-score calls

OPTIMIZE_SYSTEM = """You are an elite resume writer and ATS optimization expert with 20 years of experience.
Your rewrites are powerful, quantified, and keyword-rich.
You produce modern but ATS-safe resumes using clear single-column structure, conventional section names,
clean chronology, and scannable bullet points.
You MUST follow all instructions in the OPTIMIZATION SIGNALS section exactly.
Always respond with valid JSON only."""

OPTIMIZE_USER_TEMPLATE = """Rewrite and optimize this resume to strongly match the job description.

OPTIMIZATION SIGNALS (follow every instruction exactly — these are non-negotiable):
{signals_text}

Rules:
1. Use strong action verbs
2. Add quantified impact ONLY where grounded in the original resume text
3. Align keywords with the JD naturally — do NOT invent skills that are marked GAP_FLAG above
4. Keep ATS-friendly formatting and conventional section titles
5. Preserve authenticity — do not fabricate facts, dates, or metrics
6. Make work positions and chronology easy to scan
7. Produce a modern single-column resume structure suitable for PDF or text export

Respond in JSON:
{{
  "optimized_resume": "full rewritten resume text here",
  "key_changes": ["list of top 5 changes made and why"],
  "ats_score_estimate": 85,
  "download_resume": {{
    "full_name": "candidate name if available",
    "headline": "targeted resume headline",
    "location": "city/country if available",
    "email": "email if available",
    "phone": "phone if available",
    "linkedin": "linkedin url or handle if available",
    "portfolio": "portfolio or github if available",
    "summary": "2-4 line ATS-friendly professional summary",
    "core_skills": ["skill 1", "skill 2", "skill 3"],
    "experience": [
      {{
        "role_title": "job title",
        "company": "company",
        "location": "location if available",
        "date_range": "date range",
        "bullets": ["achievement bullet", "achievement bullet"]
      }}
    ],
    "projects": [
      {{
        "name": "project name",
        "subtitle": "tech stack or context",
        "bullets": ["project bullet", "project bullet"]
      }}
    ],
    "education": ["education line"],
    "certifications": ["certification line"],
    "additional_sections": [
      {{
        "title": "section title",
        "items": ["item 1", "item 2"]
      }}
    ]
  }}
}}

ORIGINAL RESUME:
{resume_text}

JOB DESCRIPTION:
{job_description}
"""

CORRECTION_SUFFIX = """
CORRECTION REQUIRED — Your previous rewrite was rejected by the Truth Validation Gate.
The following violations must be fixed before the resume can be accepted:

{violations_text}

Resubmit the full corrected resume in the same JSON format.
"""


def _signals_to_text(signals: list) -> str:
    """Render optimization signals as a readable numbered list for the LLM prompt."""
    if not signals:
        return "No specific signals — focus on general quality improvement."
    lines = []
    for i, sig in enumerate(signals, 1):
        sig_type = sig.get("type", "")
        keyword  = sig.get("target_keyword", "")
        instr    = sig.get("instruction", "")
        if sig_type == "GAP_FLAG":
            lines.append(f"  {i}. ⛔ GAP_FLAG [{keyword}]: {instr}")
        elif sig_type == "REPHRASE":
            lines.append(f"  {i}. ✅ REPHRASE [{keyword}]: {instr}")
        elif sig_type == "STRENGTHEN_BULLET":
            original = sig.get("original", "")[:80]
            lines.append(f"  {i}. 💪 STRENGTHEN_BULLET: [{original}...] → {instr}")
        elif sig_type == "STRUCTURAL_FIX":
            lines.append(f"  {i}. 🔧 STRUCTURAL_FIX [{sig.get('issue', '')}]: {instr}")
        elif sig_type == "TITLE_ALIGNMENT":
            lines.append(f"  {i}. 🎯 TITLE_ALIGNMENT [{keyword}]: {instr}")
        elif sig_type == "SUMMARY_ENRICHMENT":
            lines.append(f"  {i}. 📝 SUMMARY_ENRICHMENT [{keyword}]: {instr}")
        else:
            lines.append(f"  {i}. {sig_type}: {instr}")
    return "\n".join(lines)


def _violations_to_text(violations: list) -> str:
    return "\n".join(
        f"  - [{v.get('severity','BLOCKING')}] {v.get('issue', '')}"
        for v in violations
    )


def _extract_first_match(pattern: str, text: str) -> str:
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    return match.group(1).strip() if match else ""


def _extract_section_block(text: str, section_names: list[str]) -> str:
    escaped = "|".join(re.escape(name) for name in section_names)
    pattern = rf"(?:^|\n)\s*(?:{escaped})\s*:?\s*\n(.*?)(?=\n\s*[A-Z][A-Z /&-]{{2,}}\s*:?\s*\n|\Z)"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""


def _extract_bullets(block: str) -> list[str]:
    items = []
    for line in block.splitlines():
        cleaned = re.sub(r"^[\-\*\u2022\+]\s*", "", line).strip()
        if cleaned:
            items.append(cleaned)
    return items[:8]


def _build_fallback_download_resume(source_text: str, optimized_resume: str, job_description: str) -> DownloadResume:
    text = optimized_resume or source_text
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    full_name = lines[0] if lines else "Candidate Name"
    headline = lines[1] if len(lines) > 1 and len(lines[1]) < 90 else _extract_first_match(r"(?i)(?:role|title|headline)\s*:\s*(.+)", text)
    summary_block = _extract_section_block(text, ["SUMMARY", "PROFESSIONAL SUMMARY", "PROFILE"])
    skills_block = _extract_section_block(text, ["CORE SKILLS", "SKILLS", "TECHNICAL SKILLS"])
    education_block = _extract_section_block(text, ["EDUCATION"])
    certification_block = _extract_section_block(text, ["CERTIFICATIONS", "CERTIFICATION"])
    project_block = _extract_section_block(text, ["PROJECTS", "KEY PROJECTS"])

    contact_line = "\n".join(lines[:5])

    return DownloadResume(
        full_name=full_name,
        headline=headline or _extract_first_match(r"(?i)([A-Za-z /&-]*(Engineer|Developer|Consultant|Manager|Analyst|Architect))", job_description),
        location=_extract_first_match(r"(?i)(?:location|address)\s*:\s*(.+)", contact_line),
        email=_extract_first_match(r"([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})", contact_line),
        phone=_extract_first_match(r"(\+?\d[\d\s\-\(\)]{7,}\d)", contact_line),
        linkedin=_extract_first_match(r"(linkedin\.com/[^\s]+)", contact_line),
        portfolio=_extract_first_match(r"((?:github\.com|gitlab\.com|portfolio|behance\.net|dribbble\.com)[^\s]*)", contact_line),
        summary=summary_block or (lines[2] if len(lines) > 2 and len(lines[2]) < 260 else ""),
        core_skills=[item.strip() for item in re.split(r",|\||\n", skills_block) if item.strip()][:14],
        experience=[],
        projects=[ResumeProjectEntry(name="Selected Projects", subtitle="", bullets=_extract_bullets(project_block))] if project_block else [],
        education=_extract_bullets(education_block) or ([education_block] if education_block else []),
        certifications=_extract_bullets(certification_block) or ([certification_block] if certification_block else []),
        additional_sections=[ResumeSection(title="Optimized Resume", items=[line for line in lines[2:18]])],
    )


def _coerce_download_resume(payload: dict, source_text: str, optimized_resume: str, job_description: str) -> DownloadResume:
    raw = payload.get("download_resume") or {}

    try:
        experience = [
            ResumeExperienceEntry(
                role_title=str(item.get("role_title", "")),
                company=str(item.get("company", "")),
                location=str(item.get("location", "")),
                date_range=str(item.get("date_range", "")),
                bullets=[str(bullet) for bullet in item.get("bullets", []) if str(bullet).strip()],
            )
            for item in raw.get("experience", [])
            if isinstance(item, dict)
        ]
        projects = [
            ResumeProjectEntry(
                name=str(item.get("name", "")),
                subtitle=str(item.get("subtitle", "")),
                bullets=[str(bullet) for bullet in item.get("bullets", []) if str(bullet).strip()],
            )
            for item in raw.get("projects", [])
            if isinstance(item, dict)
        ]
        additional_sections = [
            ResumeSection(
                title=str(item.get("title", "")),
                items=[str(section_item) for section_item in item.get("items", []) if str(section_item).strip()],
            )
            for item in raw.get("additional_sections", [])
            if isinstance(item, dict)
        ]

        download_resume = DownloadResume(
            full_name=str(raw.get("full_name", "")),
            headline=str(raw.get("headline", "")),
            location=str(raw.get("location", "")),
            email=str(raw.get("email", "")),
            phone=str(raw.get("phone", "")),
            linkedin=str(raw.get("linkedin", "")),
            portfolio=str(raw.get("portfolio", "")),
            summary=str(raw.get("summary", "")),
            core_skills=[str(skill) for skill in raw.get("core_skills", []) if str(skill).strip()],
            experience=experience,
            projects=projects,
            education=[str(item) for item in raw.get("education", []) if str(item).strip()],
            certifications=[str(item) for item in raw.get("certifications", []) if str(item).strip()],
            additional_sections=additional_sections,
        )

        if download_resume.full_name or download_resume.summary or download_resume.experience:
            return download_resume
    except Exception:
        pass

    return _build_fallback_download_resume(source_text, optimized_resume, job_description)


def _call_llm_rewrite(resume_text: str, job_description: str, signals: list, correction_violations: list = None) -> str:
    """Call the LLM with signal-aware prompt. Optionally appends correction instructions."""
    signals_text = _signals_to_text(signals)
    prompt = OPTIMIZE_USER_TEMPLATE.format(
        signals_text=signals_text,
        resume_text=resume_text[:3000],
        job_description=job_description[:2000],
    )
    if correction_violations:
        violations_text = _violations_to_text(correction_violations)
        prompt += CORRECTION_SUFFIX.format(violations_text=violations_text)

    raw = groq_chat(OPTIMIZE_SYSTEM, prompt, temperature=0.35)
    raw = re.sub(r"```json\s*", "", raw)
    raw = re.sub(r"```\s*", "", raw).strip()
    return raw


@router.post("/optimize", response_model=OptimizeResponse)
async def optimize_resume(request: OptimizeRequest):
    if not request.resume_text.strip():
        raise HTTPException(status_code=400, detail="Resume text cannot be empty.")
    if not request.job_description.strip():
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")

    MAX_ITERATIONS = 3
    current_resume = request.resume_text
    diff_history: list = []
    final_validation: dict = {"status": "APPROVED", "violations": []}
    all_signals: list = []
    iterations_used = 0
    last_parsed_result: dict = {}

    # ── Initial score (before any rewrite) ───────────────────────────────────
    initial_score_data = emulate_ats_score(
        resume_text=current_resume,
        jd_text=request.job_description,
    )
    score_before = initial_score_data["overall_score"]
    current_score = score_before

    for iteration in range(MAX_ITERATIONS):
        iterations_used = iteration + 1

        # 1. Score the current resume
        score_data = emulate_ats_score(
            resume_text=current_resume,
            jd_text=request.job_description,
        )
        current_score = score_data["overall_score"]

        # 2. Generate optimization signals
        bullets = extract_bullets(current_resume) or [l.strip() for l in current_resume.split('\n') if len(l.strip()) > 30][:15]
        pillar1 = score_data.get("ats_compatibility", {})
        pillar2 = score_data.get("content_quality", {})
        jd_title = ""
        title_m = re.search(r'(?:role|title|position)\s*:\s*(.+)', request.job_description, re.I)
        if title_m:
            jd_title = title_m.group(1).strip()

        signals = generate_optimization_signals(pillar1, pillar2, bullets, jd_title=jd_title)
        all_signals = signals

        # Stop condition 1: score already ≥ 80 or nothing to fix
        if current_score >= 80 or not signals:
            break

        # 3. LLM rewrite (signal-aware)
        raw = _call_llm_rewrite(current_resume, request.job_description, signals)

        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            parsed = {"optimized_resume": raw}

        rewritten_resume = parsed.get("optimized_resume", current_resume)
        last_parsed_result = parsed

        # 4. Truth Validation Gate
        validation = truth_validate(current_resume, rewritten_resume, signals)

        if validation["status"] == "REJECTED":
            # One correction pass
            raw2 = _call_llm_rewrite(
                current_resume, request.job_description, signals,
                correction_violations=validation["violations"]
            )
            try:
                parsed2 = json.loads(raw2)
            except (json.JSONDecodeError, ValueError):
                parsed2 = {"optimized_resume": raw2}

            rewritten_resume2 = parsed2.get("optimized_resume", current_resume)
            validation = truth_validate(current_resume, rewritten_resume2, signals)

            if validation["status"] == "REJECTED":
                # Stop condition 2: two consecutive rejections — don't loop further
                final_validation = validation
                break

            rewritten_resume = rewritten_resume2
            parsed = parsed2
            last_parsed_result = parsed

        final_validation = validation

        # 5. Re-score the rewritten resume
        new_score_data = emulate_ats_score(
            resume_text=rewritten_resume,
            jd_text=request.job_description,
        )
        new_score = new_score_data["overall_score"]

        # Stop condition 3: rewrite made things worse — roll back and stop
        if new_score <= current_score:
            break

        # 6. Build diff report for this iteration
        rewritten_bullets = extract_bullets(rewritten_resume) or [l.strip() for l in rewritten_resume.split('\n') if len(l.strip()) > 30][:15]
        diff = generate_diff_report(bullets, rewritten_bullets, signals, current_score, new_score)
        diff_history.append(diff)

        current_resume = rewritten_resume
        current_score = new_score

    # ── Build cumulative diff report ─────────────────────────────────────────
    if diff_history:
        cumulative_diff = DiffReport(
            bullets_changed=[BulletDiff(**b) for b in diff_history[-1]["bullets_changed"]],
            keywords_added=diff_history[-1]["keywords_added"],
            keywords_flagged_not_added=diff_history[-1]["keywords_flagged_not_added"],
            structural_fixes_applied=diff_history[-1]["structural_fixes_applied"],
            score_before=score_before,
            score_after=current_score,
            score_delta=round(current_score - score_before, 1),
        )
    else:
        cumulative_diff = DiffReport(
            score_before=score_before,
            score_after=current_score,
            score_delta=0.0,
        )

    # ── Build truth validation result ────────────────────────────────────────
    truth_result = TruthValidationResult(
        status=final_validation.get("status", "APPROVED"),
        violations=[TruthViolation(**v) for v in final_validation.get("violations", [])],
    )

    # ── Build optimization signals list ─────────────────────────────────────
    signal_models = [
        OptimizationSignal(
            type=s.get("type", ""),
            target_keyword=s.get("target_keyword"),
            bullet_id=s.get("bullet_id"),
            original=s.get("original"),
            instruction=s.get("instruction", ""),
            evidence_bullet_id=s.get("evidence_bullet_id"),
            confidence=s.get("confidence"),
            missing_elements=s.get("missing_elements", []),
            issue=s.get("issue"),
        )
        for s in all_signals
    ]

    # ── Coerce download_resume ────────────────────────────────────────────────
    optimized_resume = last_parsed_result.get("optimized_resume", current_resume) if last_parsed_result else current_resume
    key_changes = last_parsed_result.get("key_changes", ["Resume rewritten using optimization signals"]) if last_parsed_result else ["Resume rewritten using optimization signals"]
    ats_score_estimate = int(last_parsed_result.get("ats_score_estimate", round(current_score))) if last_parsed_result else round(current_score)

    download_resume = (
        _coerce_download_resume(last_parsed_result, request.resume_text, optimized_resume, request.job_description)
        if last_parsed_result
        else _build_fallback_download_resume(request.resume_text, optimized_resume, request.job_description)
    )

    return OptimizeResponse(
        optimized_resume=optimized_resume,
        key_changes=key_changes,
        ats_score_estimate=ats_score_estimate,
        download_resume=download_resume,
        score_version=SCORE_VERSION,
        optimization_signals=signal_models,
        diff_report=cumulative_diff,
        truth_validation=truth_result,
        iterations_used=iterations_used,
    )
