"""
constants.py

Global constants for Antigravity ATS Engine V3.

Never hardcode thresholds anywhere else.
"""

from __future__ import annotations

# ==========================================================
# ATS SCORING
# ==========================================================

TARGET_ATS_SCORE = 90.0

MAX_ATS_SCORE = 100.0

MIN_ATS_SCORE = 0.0

# ==========================================================
# SCORE WEIGHTS
# Total = 100
# ==========================================================

ATS_WEIGHTS = {

    "keyword_match": 35,

    "experience": 25,

    "skills": 15,

    "projects": 10,

    "education": 5,

    "formatting": 5,

    "semantic_match": 5,

}

# ==========================================================
# KEYWORD ENGINE
# ==========================================================

CRITICAL_KEYWORD_THRESHOLD = 8

HIGH_KEYWORD_THRESHOLD = 5

MEDIUM_KEYWORD_THRESHOLD = 3

LOW_KEYWORD_THRESHOLD = 1

MAX_KEYWORDS_TO_OPTIMIZE = 30

MAX_KEYWORDS_PER_SECTION = 8

MAX_KEYWORD_REPEAT = 4

KEYWORD_STUFFING_LIMIT = 6

# ==========================================================
# SEMANTIC MATCHING
# ==========================================================

SEMANTIC_EXACT_MATCH = 100

SEMANTIC_ONTOLOGY_MATCH = 95

SEMANTIC_TECH_FAMILY = 85

SEMANTIC_PARTIAL_MATCH = 70

SEMANTIC_MIN_CONFIDENCE = 0.70

# ==========================================================
# EVIDENCE ENGINE
# ==========================================================

EVIDENCE_EXACT_MATCH = 100

EVIDENCE_ONTOLOGY_MATCH = 80

EVIDENCE_PARTIAL_MATCH = 20

EVIDENCE_METRIC_BONUS = 15

EVIDENCE_ACTION_VERB_BONUS = 10

EVIDENCE_MIN_SCORE = 50

# ==========================================================
# PLANNER
# ==========================================================

SECTION_PRIORITY = {

    "experience": 1,

    "skills": 2,

    "summary": 3,

    "projects": 4,

    "certifications": 5,

    "education": 6,

    "formatting": 7,

}

MAX_SIGNALS_PER_SECTION = 10

MAX_TOTAL_SIGNALS = 50

MAX_OPTIMIZATION_ITERATIONS = 5

MIN_EXPECTED_GAIN = 0.5

# ==========================================================
# SIGNAL PRIORITY
# ==========================================================

SIGNAL_PRIORITY_WEIGHT = {

    "critical": 4,

    "high": 3,

    "medium": 2,

    "low": 1,

}

# ==========================================================
# ATS GAIN ESTIMATION
# ==========================================================

ESTIMATED_GAIN = {

    "REPHRASE": 2.5,

    "STRENGTHEN": 2.0,

    "ADD": 1.8,

    "STRUCTURAL_FIX": 3.5,

    "GAP_FLAG": 0.0,

    "REMOVE": -0.5,

}

# ==========================================================
# CONFIDENCE
# ==========================================================

CONFIDENCE = {

    "VERY_HIGH": 0.99,

    "HIGH": 0.95,

    "MEDIUM": 0.80,

    "LOW": 0.60,

}

# ==========================================================
# SECTION WEIGHTS
# ==========================================================

SECTION_WEIGHT = {

    "summary": 1.10,

    "skills": 1.20,

    "experience": 1.50,

    "projects": 1.00,

    "education": 0.50,

    "certifications": 0.75,

    "formatting": 1.00,

}

# ==========================================================
# LLM
# ==========================================================

LLM_TEMPERATURE = 0.2

LLM_MAX_RETRIES = 3

LLM_MAX_TOKENS = 4000

LLM_TIMEOUT = 60

# ==========================================================
# VALIDATION
# ==========================================================

MAX_METRIC_PERCENT = 100

MAX_SCORE_DELTA = 30

MIN_CONFIDENCE_TO_REWRITE = 0.75

BLOCK_UNSUPPORTED_KEYWORDS = True

BLOCK_COMPANY_CHANGES = True

BLOCK_DATE_CHANGES = True

BLOCK_TITLE_CHANGES = False

# ==========================================================
# FORMATTING
# ==========================================================

MAX_BULLETS_PER_ROLE = 6

MIN_BULLETS_PER_ROLE = 3

MAX_BULLET_LENGTH = 180

MIN_BULLET_LENGTH = 40

MAX_SUMMARY_LINES = 5

MAX_SKILLS = 30

# ==========================================================
# LOGGING
# ==========================================================

LOG_LEVEL = "INFO"

ENABLE_DEBUG_LOGS = False

# ==========================================================
# JSON VERSION
# ==========================================================

ENGINE_VERSION = "3.0"

JSON_SCHEMA_VERSION = "1.0"
