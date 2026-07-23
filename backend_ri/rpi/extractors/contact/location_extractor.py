"""
Improved Location Extractor parsing City, State, Country, Postal Code, and Remote/Hybrid status.
"""

import re
from typing import List, Dict, Any, Optional
from ...models.contact import Location

POSTAL_CODE_REGEX = r"\b\d{5,6}\b|\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b"

class LocationExtractor:
    """Extracts City, State, Country, Postal Code, and Remote/Hybrid status."""

    def __init__(self, contact_patterns: Dict[str, Any]) -> None:
        self.keywords = contact_patterns.get("location_keywords", [])

    def extract_location(self, text: str) -> Optional[Location]:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        raw_loc = ""
        is_remote = "remote" in text.lower()
        is_hybrid = "hybrid" in text.lower()

        for l_str in lines:
            if any(kw.lower() in l_str.lower() for kw in self.keywords):
                raw_loc = l_str
                break

        if not raw_loc and not is_remote and not is_hybrid:
            return None

        postal_code = None
        if raw_loc:
            post_match = re.search(POSTAL_CODE_REGEX, raw_loc)
            if post_match:
                postal_code = post_match.group(0)

        city = None
        state = None
        country = None

        if raw_loc:
            # Strip postal code for clean city/country split
            clean_str = re.sub(POSTAL_CODE_REGEX, "", raw_loc).strip()
            parts = [p.strip() for p in clean_str.split(",") if p.strip()]

            if len(parts) == 1:
                # E.g. "Bengaluru" or "Hyderabad India"
                sub_parts = parts[0].split()
                if len(sub_parts) >= 2 and sub_parts[-1].lower() in ("india", "usa", "uk", "canada", "australia", "germany"):
                    country = sub_parts[-1].title()
                    city = " ".join(sub_parts[:-1]).title()
                else:
                    city = parts[0].title()
            elif len(parts) == 2:
                city = parts[0].title()
                possible_country = parts[1].title()
                if possible_country.lower() in ("india", "usa", "united states", "uk", "canada", "australia", "germany", "uae"):
                    country = possible_country
                else:
                    state = possible_country
            elif len(parts) >= 3:
                city = parts[0].title()
                state = parts[1].title()
                country = parts[2].title()

        return Location(
            city=city,
            state=state,
            country=country,
            postal_code=postal_code,
            raw_text=raw_loc,
            is_remote=is_remote,
            is_hybrid=is_hybrid,
        )
