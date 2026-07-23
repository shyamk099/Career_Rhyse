"""
Layout Normalization Refinement Engine (Native PyMuPDF Hierarchy Splitter & Block Refiner).
"""

import re
from typing import List, Dict, Any, Tuple
from ..models.layout import TextBlock, TextLine, Word, Paragraph, BoundingBox, FontStatistics
from ..models.document import TextDocument, Page
from ..utils.geometry import get_bbox_dict, vertical_gap, horizontal_gap
from ..utils.logger import setup_logger

logger = setup_logger("RPI.BlockDetector")

HEADING_KEYWORDS = {
    "experience", "work experience", "professional experience", "employment history",
    "education", "academic history", "projects", "key projects", "personal projects",
    "skills", "technical skills", "core competencies", "certifications", "licenses",
    "summary", "professional summary", "about me", "objective", "achievements",
    "awards", "honors", "publications", "languages", "interests"
}

BULLET_CHARACTERS = {"•", "", "-", "*", "▪", "▸", "–", "—", "o"}

class BlockDetector:
    """Refines native document structure into normalized, isolated visual blocks without merging unrelated text regions."""

    def detect_blocks(self, text_doc: TextDocument) -> List[List[TextBlock]]:
        """Refines blocks for each page using native document hierarchy."""
        logger.info(f"BlockDetector normalizing native structure for file type: {text_doc.file_type}")
        pages_blocks: List[List[TextBlock]] = []

        for page_num, page in enumerate(text_doc.pages, start=1):
            page_blocks = self._refine_page_blocks(page, page_num, text_doc.file_type)
            pages_blocks.append(page_blocks)

        return pages_blocks

    def _refine_page_blocks(self, page: Page, page_number: int, file_type: str) -> List[TextBlock]:
        refined_blocks: List[TextBlock] = []
        block_counter = 0

        # Compute page average font size
        page_avg_font = 10.0
        if page.extracted_words:
            sizes = [w.font_size for w in page.extracted_words if w.font_size > 0]
            if sizes:
                page_avg_font = sum(sizes) / len(sizes)

        # PDF Native Block Refinement
        if file_type == "pdf" and page.coordinates:
            for coord_idx, coord in enumerate(page.coordinates):
                bbox_tuple = coord.get("bbox", (0.0, 0.0, 0.0, 0.0))
                raw_text = coord.get("text", "").strip()
                if not raw_text:
                    continue

                raw_lines = [l for l in raw_text.splitlines() if l.strip()]

                # Split multi-region native blocks (e.g. heading + body or name + contact info)
                split_line_groups = self._split_native_block_lines(raw_lines, page, page_avg_font)

                for group in split_line_groups:
                    group_text = "\n".join(group).strip()
                    if not group_text:
                        continue

                    # Extract line models for group
                    lines, words = self._build_lines_for_group(group, page)
                    bbox = self._calculate_group_bbox(lines, bbox_tuple)

                    font_stats = self._calculate_font_statistics(words, page_avg_font)
                    is_heading, score, b_type = self._evaluate_heading_and_type(group_text, font_stats, page_avg_font, bbox, page.height)

                    block_id_str = f"p{page_number}_b{block_counter}"
                    para_id_str = f"p{page_number}_b{block_counter}_p0"

                    para = Paragraph(
                        paragraph_id=para_id_str,
                        block_id=block_id_str,
                        column_id=0,
                        text=group_text,
                        line_ids=[l.line_id for l in lines],
                        lines=lines,
                        bounding_box=bbox,
                    )

                    tb = TextBlock(
                        block_id=block_id_str,
                        page_number=page_number,
                        column_id=0,
                        block_type=b_type,
                        bounding_box=bbox,
                        center_x=bbox.center_x,
                        center_y=bbox.center_y,
                        text=group_text,
                        paragraph_ids=[para_id_str],
                        paragraphs=[para],
                        line_ids=[l.line_id for l in lines],
                        lines=lines,
                        font_statistics=font_stats,
                        line_count=len(lines),
                        word_count=sum(len(l.words) for l in lines),
                        reading_order_index=block_counter,
                        confidence=1.0,
                        heading_score=score,
                        is_heading_candidate=is_heading,
                    )
                    refined_blocks.append(tb)
                    block_counter += 1
        else:
            # Fallback for DOCX / TXT
            raw_paragraphs = [p.strip() for p in re.split(r'\r?\n\r?\n|\r?\n', page.text) if p.strip()]
            for p_text in raw_paragraphs:
                lines, words = self._build_fallback_lines(p_text, block_counter, page_number)
                bbox = BoundingBox()
                font_stats = self._calculate_font_statistics(words, page_avg_font)
                is_heading, score, b_type = self._evaluate_heading_and_type(p_text, font_stats, page_avg_font, bbox, page.height)

                block_id_str = f"p{page_number}_b{block_counter}"
                para_id_str = f"p{page_number}_b{block_counter}_p0"

                para = Paragraph(
                    paragraph_id=para_id_str,
                    block_id=block_id_str,
                    column_id=0,
                    text=p_text,
                    line_ids=[l.line_id for l in lines],
                    lines=lines,
                    bounding_box=bbox,
                )

                tb = TextBlock(
                    block_id=block_id_str,
                    page_number=page_number,
                    column_id=0,
                    block_type=b_type,
                    bounding_box=bbox,
                    center_x=0.0,
                    center_y=0.0,
                    text=p_text,
                    paragraph_ids=[para_id_str],
                    paragraphs=[para],
                    line_ids=[l.line_id for l in lines],
                    lines=lines,
                    font_statistics=font_stats,
                    line_count=len(lines),
                    word_count=sum(len(l.words) for l in lines),
                    reading_order_index=block_counter,
                    confidence=1.0,
                    heading_score=score,
                    is_heading_candidate=is_heading,
                )
                refined_blocks.append(tb)
                block_counter += 1

        return refined_blocks

    def _split_native_block_lines(self, lines: List[str], page: Page, page_avg_font: float) -> List[List[str]]:
        """Splits native block lines if they contain candidate section headings or candidate names."""
        groups: List[List[str]] = []
        current_group: List[str] = []

        for line_str in lines:
            line_clean = line_str.strip()
            if not line_clean:
                continue

            lower = line_clean.lower().strip(":")

            # Heading candidate line check
            is_heading_line = (lower in HEADING_KEYWORDS) or (line_clean.isupper() and len(line_clean.split()) <= 4 and len(line_clean) <= 50)
            
            # Short standalone title or contact line split check
            is_short_title = len(line_clean.split()) <= 3 and line_clean.istitle() and not line_clean.endswith(".")

            if is_heading_line or is_short_title:
                if current_group:
                    groups.append(current_group)
                    current_group = []
                groups.append([line_clean])
            else:
                current_group.append(line_clean)

        if current_group:
            groups.append(current_group)

        return groups if groups else [lines]

    def _build_lines_for_group(self, group_lines: List[str], page: Page) -> Tuple[List[TextLine], List[Word]]:
        lines: List[TextLine] = []
        words: List[Word] = []
        line_counter = 0

        for line_text in group_lines:
            # Find matching extracted line from page
            matched_ex = None
            for ex in page.extracted_lines:
                if ex.text.strip() == line_text.strip():
                    matched_ex = ex
                    break

            l_words: List[Word] = []
            if matched_ex:
                l_bbox = BoundingBox(
                    x0=matched_ex.bbox.get("x0", 0.0),
                    y0=matched_ex.bbox.get("y0", 0.0),
                    x1=matched_ex.bbox.get("x1", 0.0),
                    y1=matched_ex.bbox.get("y1", 0.0),
                    width=matched_ex.bbox.get("x1", 0.0) - matched_ex.bbox.get("x0", 0.0),
                    height=matched_ex.bbox.get("y1", 0.0) - matched_ex.bbox.get("y0", 0.0),
                )
                for w_idx, ew in enumerate(matched_ex.words):
                    w_obj = Word(
                        word_id=f"w_{line_counter}_{w_idx}",
                        text=ew.text,
                        bounding_box=BoundingBox(
                            x0=ew.bbox.get("x0", 0.0),
                            y0=ew.bbox.get("y0", 0.0),
                            x1=ew.bbox.get("x1", 0.0),
                            y1=ew.bbox.get("y1", 0.0),
                            width=ew.bbox.get("x1", 0.0) - ew.bbox.get("x0", 0.0),
                            height=ew.bbox.get("y1", 0.0) - ew.bbox.get("y0", 0.0),
                        ),
                        font_size=ew.font_size,
                        font_name=ew.font_name,
                        bold=ew.is_bold,
                        italic=ew.is_italic,
                    )
                    l_words.append(w_obj)
                    words.append(w_obj)
            else:
                l_bbox = BoundingBox()
                for w_idx, w_str in enumerate(line_text.split()):
                    w_obj = Word(word_id=f"w_{line_counter}_{w_idx}", text=w_str, bounding_box=l_bbox, font_size=10.0)
                    l_words.append(w_obj)
                    words.append(w_obj)

            t_line = TextLine(
                line_id=f"l_{line_counter}",
                text=line_text,
                bounding_box=l_bbox,
                font_size=l_words[0].font_size if l_words else 10.0,
                font_name=l_words[0].font_name if l_words else "Helvetica",
                bold=any(w.bold for w in l_words),
                italic=any(w.italic for w in l_words),
                alignment="left",
                confidence=1.0,
                word_ids=[w.word_id for w in l_words],
                words=l_words,
            )
            lines.append(t_line)
            line_counter += 1

        return lines, words

    def _build_fallback_lines(self, text: str, block_idx: int, page_num: int) -> Tuple[List[TextLine], List[Word]]:
        lines: List[TextLine] = []
        words: List[Word] = []
        line_counter = 0

        for line_str in text.splitlines():
            line_trimmed = line_str.strip()
            if not line_trimmed:
                continue

            l_words: List[Word] = []
            for w_idx, w_str in enumerate(line_trimmed.split()):
                w_obj = Word(word_id=f"p{page_num}_b{block_idx}_l{line_counter}_w{w_idx}", text=w_str, font_size=10.0)
                l_words.append(w_obj)
                words.append(w_obj)

            tl = TextLine(
                line_id=f"p{page_num}_b{block_idx}_l{line_counter}",
                text=line_trimmed,
                font_size=10.0,
                bold=line_trimmed.isupper() and len(line_trimmed) > 3,
                italic=False,
                alignment="left",
                confidence=1.0,
                word_ids=[w.word_id for w in l_words],
                words=l_words,
            )
            lines.append(tl)
            line_counter += 1

        return lines, words

    def _calculate_group_bbox(self, lines: List[TextLine], fallback_bbox: Tuple[float, float, float, float]) -> BoundingBox:
        valid_boxes = [l.bounding_box for l in lines if l.bounding_box.width > 0]
        if not valid_boxes:
            x0, y0, x1, y1 = fallback_bbox
            return BoundingBox(
                x0=float(x0), y0=float(y0), x1=float(x1), y1=float(y1),
                width=float(x1 - x0), height=float(y1 - y0),
                center_x=float((x0 + x1) / 2.0), center_y=float((y0 + y1) / 2.0)
            )

        x0 = min(b.x0 for b in valid_boxes)
        y0 = min(b.y0 for b in valid_boxes)
        x1 = max(b.x1 for b in valid_boxes)
        y1 = max(b.y1 for b in valid_boxes)

        return BoundingBox(
            x0=x0, y0=y0, x1=x1, y1=y1,
            width=x1 - x0, height=y1 - y0,
            center_x=(x0 + x1) / 2.0, center_y=(y0 + y1) / 2.0
        )

    def _calculate_font_statistics(self, words: List[Word], fallback_avg: float) -> FontStatistics:
        if not words:
            return FontStatistics(
                avg_font_size=fallback_avg, max_font_size=fallback_avg, min_font_size=fallback_avg,
                dominant_font="Helvetica", dominant_font_size=fallback_avg, bold_ratio=0.0, italic_ratio=0.0
            )

        sizes = [w.font_size for w in words if w.font_size > 0]
        if not sizes:
            sizes = [fallback_avg]

        avg_size = sum(sizes) / len(sizes)
        max_size = max(sizes)
        min_size = min(sizes)

        size_counts: Dict[float, int] = {}
        for s in sizes:
            size_counts[s] = size_counts.get(s, 0) + 1
        dominant_size = max(size_counts, key=size_counts.get)

        bold_count = sum(1 for w in words if w.bold)
        italic_count = sum(1 for w in words if w.italic)

        font_name = words[0].font_name or "Helvetica"

        return FontStatistics(
            avg_font_size=round(avg_size, 2),
            max_font_size=round(max_size, 2),
            min_font_size=round(min_size, 2),
            dominant_font=font_name,
            dominant_font_size=round(dominant_size, 2),
            bold_ratio=round(bold_count / len(words), 2),
            italic_ratio=round(italic_count / len(words), 2),
        )

    def _evaluate_heading_and_type(self, text: str, font_stats: FontStatistics, page_avg_size: float, bbox: BoundingBox, page_height: float) -> Tuple[bool, float, str]:
        cleaned = text.strip()
        if not cleaned:
            return False, 0.0, "UNKNOWN"

        if bbox.height > 0:
            if bbox.y1 <= 50.0:
                return False, 0.0, "HEADER"
            elif bbox.y0 >= (page_height or 792.0) - 50.0:
                return False, 0.0, "FOOTER"

        first_char = cleaned[0]
        if first_char in BULLET_CHARACTERS or bool(re.match(r"^\d+[\.\)]", cleaned)):
            return False, 0.0, "LIST"

        if len(cleaned) > 70:
            return False, 0.0, "TEXT"

        lower = cleaned.lower().strip(":")
        word_count = len(cleaned.split())

        score = 0.0
        if lower in HEADING_KEYWORDS:
            score += 0.50
        elif any(kw in lower for kw in HEADING_KEYWORDS) and word_count <= 4:
            score += 0.35

        if font_stats.max_font_size > page_avg_size + 0.5:
            score += 0.25

        if font_stats.bold_ratio > 0.5:
            score += 0.20

        if cleaned.isupper() and word_count <= 5:
            score += 0.15
        elif cleaned.istitle() and word_count <= 4 and not cleaned.endswith("."):
            score += 0.10

        is_heading = score >= 0.45
        block_type = "HEADING" if is_heading else "TEXT"

        return is_heading, round(score, 2), block_type
