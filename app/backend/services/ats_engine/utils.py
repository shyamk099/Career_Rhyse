"""
utils.py

Common helper functions for Antigravity ATS Engine V3.

Shared by

- ATS Scorer
- Optimization Engine
- Truth Validator
- Diff Engine
- Explainability
"""

from __future__ import annotations

import re
import math
from difflib import SequenceMatcher
from collections import Counter
from typing import Dict, List, Tuple, Optional


# ==========================================================
# TEXT CLEANING
# ==========================================================

def normalize_text(text: str) -> str:
    """
    Normalize text for matching.
    """
    if not text:
        return ""

    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s#+./-]", "", text)

    return text.strip()


# ==========================================================
# TOKENIZATION
# ==========================================================

def tokenize(text: str) -> List[str]:

    return normalize_text(text).split()


# ==========================================================
# SIMILARITY
# ==========================================================

def similarity(a: str, b: str) -> float:

    return SequenceMatcher(

        None,

        normalize_text(a),

        normalize_text(b),

    ).ratio()


# ==========================================================
# WORD FREQUENCY
# ==========================================================

def word_frequency(text: str) -> Dict[str, int]:

    return dict(

        Counter(

            tokenize(text)

        )

    )


# ==========================================================
# KEYWORD EXTRACTION
# ==========================================================

STOPWORDS = {

    "the",

    "and",

    "for",

    "with",

    "using",

    "experience",

    "required",

    "preferred",

    "candidate",

    "ability",

    "years",

    "year",

    "strong",

    "excellent",

}


def extract_keywords(

    text: str,

    minimum_length: int = 3,

) -> List[str]:

    words = re.findall(

        r"[A-Za-z][A-Za-z0-9#+./-]{2,}",

        text,

    )

    keywords = []

    for word in words:

        word = word.lower()

        if word in STOPWORDS:

            continue

        if len(word) < minimum_length:

            continue

        keywords.append(word)

    return keywords


# ==========================================================
# SECTION PARSER
# ==========================================================

SECTION_HEADERS = {

    "summary":[

        "summary",

        "professional summary",

        "profile",

    ],

    "skills":[

        "skills",

        "technical skills",

        "core skills",

    ],

    "experience":[

        "experience",

        "professional experience",

        "employment",

    ],

    "projects":[

        "projects",

    ],

    "education":[

        "education",

    ],

    "certifications":[

        "certifications",

        "licenses",

    ],

}


def parse_resume_sections(

    resume_text: str,

) -> Dict[str, List[str]]:

    sections = {

        "summary":[],

        "skills":[],

        "experience":[],

        "projects":[],

        "education":[],

        "certifications":[],

    }

    current = None

    for line in resume_text.splitlines():

        clean = line.strip()

        if not clean:

            continue

        lower = clean.lower()

        changed = False

        for section, aliases in SECTION_HEADERS.items():

            if any(alias == lower for alias in aliases):

                current = section

                changed = True

                break

        if changed:

            continue

        if current:

            sections[current].append(clean)

    return sections


# ==========================================================
# BULLETS
# ==========================================================

def extract_bullets(

    section: List[str],

) -> List[str]:

    bullets = []

    for line in section:

        clean = line.strip()

        if not clean:

            continue

        bullets.append(clean)

    return bullets


# ==========================================================
# NUMBERS
# ==========================================================

NUMBER_PATTERN = re.compile(

    r"\d+(\.\d+)?"

)

PERCENT_PATTERN = re.compile(

    r"\d+%"

)


def extract_numbers(

    text: str,

) -> List[str]:

    return NUMBER_PATTERN.findall(text)


def contains_percentage(

    text: str,

) -> bool:

    return bool(

        PERCENT_PATTERN.search(text)

    )


# ==========================================================
# ACTION VERBS
# ==========================================================

ACTION_VERBS = {

    "built",

    "developed",

    "implemented",

    "designed",

    "created",

    "led",

    "managed",

    "optimized",

    "improved",

    "automated",

}


def starts_with_action_verb(

    sentence: str,

) -> bool:

    if not sentence:

        return False

    first = sentence.split()[0].lower()

    return first in ACTION_VERBS


# ==========================================================
# ATS HELPERS
# ==========================================================

def keyword_density(

    keyword: str,

    text: str,

) -> float:

    words = tokenize(text)

    if not words:

        return 0

    count = words.count(

        keyword.lower()

    )

    return round(

        (count / len(words)) * 100,

        2,

    )


def keyword_exists(

    keyword: str,

    text: str,

) -> bool:

    return keyword.lower() in normalize_text(text)


# ==========================================================
# SECTION HELPERS
# ==========================================================

def flatten_sections(

    sections: Dict[str, List[str]],

) -> str:

    lines = []

    for values in sections.values():

        lines.extend(values)

    return "\n".join(lines)


# ==========================================================
# SAFE DIVISION
# ==========================================================

def safe_divide(

    numerator: float,

    denominator: float,

) -> float:

    if denominator == 0:

        return 0

    return numerator / denominator


# ==========================================================
# SCORE HELPERS
# ==========================================================

def clamp_score(

    score: float,

    minimum: float = 0,

    maximum: float = 100,

) -> float:

    return max(

        minimum,

        min(

            score,

            maximum,

        ),

    )


# ==========================================================
# MATH HELPERS
# ==========================================================

def average(

    values: List[float],

) -> float:

    if not values:

        return 0

    return sum(values) / len(values)


def cosine_placeholder(

    a: List[float],

    b: List[float],

) -> float:
    """
    Placeholder.

    V4

    Replace with embeddings.
    """

    return 0.0


# ==========================================================
# UUID
# ==========================================================

import uuid


def generate_id() -> str:

    return str(

        uuid.uuid4()

    )