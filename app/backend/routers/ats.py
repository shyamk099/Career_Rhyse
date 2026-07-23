from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from typing import List, Optional, Dict, Any
from services.ats_emulator import emulate_ats_score, extract_bullets, generate_optimization_signals
from services.resume_parser import parse_resume
import re

router = APIRouter()


@router.post("/ats-score")
async def ats_score(
    resume_file: UploadFile = File(None),
    resume_text: str = Form(None),
    jd_text: str = Form(None),
):
    # 1. Extract resume text
    file_bytes = None
    filename = None
    
    if resume_file and resume_file.filename:
        file_bytes = await resume_file.read()
        filename = resume_file.filename
        try:
            parsed = parse_resume(file_bytes=file_bytes, filename=filename)
            resume_raw = parsed["raw_text"]
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to parse resume file: {str(e)}")
    elif resume_text and resume_text.strip():
        resume_raw = resume_text
    else:
        raise HTTPException(status_code=400, detail="Provide either a resume PDF/DOCX file or paste resume text.")

    # 2. Call ATS scoring engine
    result = emulate_ats_score(
        resume_text=resume_raw,
        jd_text=jd_text,
        file_bytes=file_bytes,
        filename=filename
    )

    # 3. Generate v2 optimization signals
    bullets = extract_bullets(resume_raw) or [l.strip() for l in resume_raw.split('\n') if len(l.strip()) > 30][:15]
    pillar1 = result.get("ats_compatibility", {})
    pillar2 = result.get("content_quality", {})
    jd_title = ""
    if jd_text:
        title_m = re.search(r'(?:role|title|position)\s*:\s*(.+)', jd_text, re.I)
        if title_m:
            jd_title = title_m.group(1).strip()
            result.setdefault("scored_against", {})["jd_title"] = jd_title

    signals = generate_optimization_signals(pillar1, pillar2, bullets, jd_title=jd_title)

    # 4. Return v2 contract
    result["score_version"] = "v2.0"
    result["optimization_signals"] = signals
    return result
