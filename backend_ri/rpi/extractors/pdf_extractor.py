"""
PDF Extractor Implementation with PyMuPDF font, span, and word coordinate extraction.
"""

import os
from typing import List, Dict, Any
from ..interfaces.extractor import IExtractor
from ..models.document import TextDocument, Page, DocumentMetadata, Word, TextSpan, ExtractedLine
from ..exceptions import ExtractionException, ValidationException
from ..utils.logger import setup_logger

logger = setup_logger("RPI.PDFExtractor")

class PDFExtractor(IExtractor):
    """PDF text, font, span, page, coordinate, and metadata extractor."""

    def extract(self, file_path: str) -> TextDocument:
        """Extract text, font properties, and metadata from PDF file."""
        logger.info(f"Extracting text and font details from PDF: {file_path}")
        
        try:
            return self._extract_pymupdf(file_path)
        except ValidationException:
            raise
        except Exception as e:
            logger.warning(f"PyMuPDF extraction failed for {file_path}: {str(e)}. Attempting pdfplumber fallback.")
            try:
                return self._extract_pdfplumber(file_path)
            except Exception as fallback_err:
                logger.error(f"Both PyMuPDF and pdfplumber failed for {file_path}: {str(fallback_err)}")
                raise ExtractionException(f"Failed to extract PDF content: {str(fallback_err)}") from fallback_err

    def _extract_pymupdf(self, file_path: str) -> TextDocument:
        import fitz  # PyMuPDF
        
        try:
            doc = fitz.open(file_path)
        except Exception as e:
            raise ExtractionException(f"Corrupted or invalid PDF file: {str(e)}") from e

        if doc.is_encrypted:
            if not doc.authenticate(""):
                raise ValidationException(f"Password protected PDF cannot be opened: {file_path}")

        if doc.page_count == 0:
            raise ExtractionException(f"PDF document is empty (0 pages): {file_path}")

        pages: List[Page] = []
        raw_text_parts: List[str] = []
        paragraphs: List[str] = []
        all_lines: List[str] = []
        all_words: List[str] = []

        for i, page in enumerate(doc):
            rect = page.rect
            page_width = float(rect.width)
            page_height = float(rect.height)

            text = page.get_text("text") or ""
            raw_text_parts.append(text)

            # Dictionary text extraction for fonts, spans, and lines
            page_dict = page.get_text("dict")
            extracted_lines: List[ExtractedLine] = []
            extracted_words: List[Word] = []
            coordinates = []
            line_counter = 0

            blocks = page_dict.get("blocks", [])
            for b in blocks:
                # Text block (type 0)
                if b.get("type") == 0:
                    bbox_tuple = b.get("bbox", (0.0, 0.0, 0.0, 0.0))
                    block_text_lines = []

                    for line in b.get("lines", []):
                        l_bbox = line.get("bbox", (0.0, 0.0, 0.0, 0.0))
                        spans: List[TextSpan] = []
                        line_text_parts = []
                        line_words: List[Word] = []

                        for span in line.get("spans", []):
                            s_text = span.get("text", "")
                            if not s_text:
                                continue

                            s_bbox = span.get("bbox", (0.0, 0.0, 0.0, 0.0))
                            font_size = float(span.get("size", 0.0))
                            font_name = str(span.get("font", ""))
                            flags = int(span.get("flags", 0))

                            is_bold = bool(flags & 2) or ("bold" in font_name.lower()) or ("heavy" in font_name.lower()) or ("black" in font_name.lower())
                            is_italic = bool(flags & 1) or ("italic" in font_name.lower()) or ("oblique" in font_name.lower())

                            t_span = TextSpan(
                                text=s_text,
                                bbox={"x0": float(s_bbox[0]), "y0": float(s_bbox[1]), "x1": float(s_bbox[2]), "y1": float(s_bbox[3])},
                                font_size=font_size,
                                font_name=font_name,
                                is_bold=is_bold,
                                is_italic=is_italic,
                            )
                            spans.append(t_span)
                            line_text_parts.append(s_text)

                            # Words within span
                            for w_str in s_text.split():
                                w_obj = Word(
                                    text=w_str,
                                    bbox={"x0": float(s_bbox[0]), "y0": float(s_bbox[1]), "x1": float(s_bbox[2]), "y1": float(s_bbox[3])},
                                    font_size=font_size,
                                    font_name=font_name,
                                    is_bold=is_bold,
                                    is_italic=is_italic,
                                )
                                line_words.append(w_obj)
                                extracted_words.append(w_obj)

                        line_str = "".join(line_text_parts).strip()
                        if line_str:
                            ex_line = ExtractedLine(
                                line_id=line_counter,
                                text=line_str,
                                bbox={"x0": float(l_bbox[0]), "y0": float(l_bbox[1]), "x1": float(l_bbox[2]), "y1": float(l_bbox[3])},
                                spans=spans,
                                words=line_words,
                            )
                            extracted_lines.append(ex_line)
                            block_text_lines.append(line_str)
                            line_counter += 1

                    full_block_text = "\n".join(block_text_lines).strip()
                    if full_block_text:
                        coordinates.append({
                            "bbox": bbox_tuple,
                            "text": full_block_text,
                        })
                        paragraphs.append(full_block_text)

            lines = [line.strip() for line in text.splitlines() if line.strip()]
            words = text.split()

            all_lines.extend(lines)
            all_words.extend(words)

            page_obj = Page(
                page_number=i + 1,
                text=text,
                lines=lines,
                words=words,
                character_count=len(text),
                word_count=len(words),
                coordinates=coordinates,
                extracted_lines=extracted_lines,
                extracted_words=extracted_words,
                width=page_width,
                height=page_height,
            )
            pages.append(page_obj)

        pdf_meta = doc.metadata or {}
        file_size = os.path.getsize(file_path)

        metadata = DocumentMetadata(
            title=pdf_meta.get("title") or None,
            author=pdf_meta.get("author") or None,
            producer=pdf_meta.get("producer") or None,
            creation_date=pdf_meta.get("creationDate") or None,
            file_type="pdf",
            file_size_bytes=file_size,
            encoding="utf-8",
            custom_properties={"extractor": "PyMuPDF"},
        )

        doc.close()
        full_text = "\n".join(raw_text_parts)

        return TextDocument(
            file_path=file_path,
            file_type="pdf",
            metadata=metadata,
            raw_text=full_text,
            pages=pages,
            paragraphs=paragraphs if paragraphs else [line for line in all_lines],
            lines=all_lines,
            words=all_words,
            character_count=len(full_text),
            word_count=len(all_words),
            page_count=len(pages),
        )

    def _extract_pdfplumber(self, file_path: str) -> TextDocument:
        import pdfplumber

        pages: List[Page] = []
        raw_text_parts: List[str] = []
        all_lines: List[str] = []
        all_words: List[str] = []

        with pdfplumber.open(file_path) as pdf:
            if len(pdf.pages) == 0:
                raise ExtractionException(f"PDF document is empty: {file_path}")

            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                raw_text_parts.append(text)
                
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                words = text.split()
                
                all_lines.extend(lines)
                all_words.extend(words)

                page_obj = Page(
                    page_number=i + 1,
                    text=text,
                    lines=lines,
                    words=words,
                    character_count=len(text),
                    word_count=len(words),
                    coordinates=[],
                    width=float(page.width),
                    height=float(page.height),
                )
                pages.append(page_obj)

        full_text = "\n".join(raw_text_parts)
        metadata = DocumentMetadata(
            file_type="pdf",
            file_size_bytes=os.path.getsize(file_path),
            encoding="utf-8",
            custom_properties={"extractor": "pdfplumber"},
        )

        return TextDocument(
            file_path=file_path,
            file_type="pdf",
            metadata=metadata,
            raw_text=full_text,
            pages=pages,
            paragraphs=all_lines,
            lines=all_lines,
            words=all_words,
            character_count=len(full_text),
            word_count=len(all_words),
            page_count=len(pages),
        )
