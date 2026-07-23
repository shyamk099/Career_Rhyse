"""
Updated ProfileClassifier with Deterministic Entity IDs.
"""

import re
from typing import List, Dict, Any, Tuple
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata

class ProfileClassifier:
    """Classifies extracted URLs with deterministic entity IDs."""

    def __init__(self, url_patterns: Dict[str, Any], social_profiles: Dict[str, Any]) -> None:
        self.url_patterns = url_patterns
        self.social_profiles = social_profiles

    def extract_and_classify_urls(self, text: str) -> Tuple[Dict[str, BaseExtractedEntity], List[BaseExtractedEntity]]:
        generic_pat = self.url_patterns.get("generic_url", r"https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?")
        raw_urls = re.findall(generic_pat, text)

        domain_pats = [
            r"linkedin\.com/(?:in|pub|company)/[a-zA-Z0-9_-]+",
            r"github\.com/[a-zA-Z0-9_-]+",
            r"leetcode\.com/(?:u/)?([a-zA-Z0-9_-]+)",
            r"hackerrank\.com/([a-zA-Z0-9_-]+)",
        ]
        for dp in domain_pats:
            for m in re.findall(dp, text):
                url_str = m if m.startswith("http") else f"https://{m}"
                if url_str not in raw_urls:
                    raw_urls.append(url_str)

        classified: Dict[str, BaseExtractedEntity] = {}
        other_links: List[BaseExtractedEntity] = []

        portfolio_domains = self.url_patterns.get("portfolio_domains", [])

        link_counter = 1
        for url in raw_urls:
            url_clean = url.rstrip(".,)")
            norm_url = url_clean if url_clean.startswith("http") else f"https://{url_clean}"
            meta = ExtractionMetadata(confidence=0.95, source="url_pattern", extractor="ProfileClassifier")
            
            url_lower = norm_url.lower()

            if "linkedin.com" in url_lower:
                classified["linkedin"] = BaseExtractedEntity(entity_id="contact_linkedin_001", value=norm_url, raw=url_clean, normalized_value=norm_url, metadata=meta)
            elif "github.com" in url_lower:
                classified["github"] = BaseExtractedEntity(entity_id="contact_github_001", value=norm_url, raw=url_clean, normalized_value=norm_url, metadata=meta)
            elif any(p in url_lower for p in portfolio_domains):
                classified["portfolio"] = BaseExtractedEntity(entity_id="contact_portfolio_001", value=norm_url, raw=url_clean, normalized_value=norm_url, metadata=meta)
            elif "leetcode.com" in url_lower:
                classified["leetcode"] = BaseExtractedEntity(entity_id="contact_leetcode_001", value=norm_url, raw=url_clean, normalized_value=norm_url, metadata=meta)
            elif "hackerrank.com" in url_lower:
                classified["hackerrank"] = BaseExtractedEntity(entity_id="contact_hackerrank_001", value=norm_url, raw=url_clean, normalized_value=norm_url, metadata=meta)
            elif "medium.com" in url_lower:
                classified["medium"] = BaseExtractedEntity(entity_id="contact_medium_001", value=norm_url, raw=url_clean, normalized_value=norm_url, metadata=meta)
            elif "twitter.com" in url_lower or "x.com" in url_lower:
                classified["twitter"] = BaseExtractedEntity(entity_id="contact_twitter_001", value=norm_url, raw=url_clean, normalized_value=norm_url, metadata=meta)
            else:
                other_links.append(BaseExtractedEntity(entity_id=f"contact_link_{link_counter:03d}", value=norm_url, raw=url_clean, normalized_value=norm_url, metadata=meta))
                link_counter += 1

        return classified, other_links
