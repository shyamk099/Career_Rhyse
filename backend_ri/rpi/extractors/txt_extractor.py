"""
TXT Extractor Implementation with automatic encoding detection.
"""

import os
from typing import List
from ..interfaces.extractor import IExtractor
from ..models.document import TextDocument, Page, DocumentMetadata
from ..exceptions import ExtractionException
from ..utils.logger import setup_logger

logger = setup_logger("RPI.TxtExtractor")

class TxtExtractor(IExtractor):
    """Plain Text (.txt) file extractor module."""

    def extract(self, file_path: str) -> TextDocument:
        """Extract text from plain text document with encoding detection."""
        logger.info(f"Extracting text from TXT file: {file_path}")
        
        raw_bytes = None
        try:
            with open(file_path, "rb") as f:
                raw_bytes = f.read()
        except Exception as e:
            raise ExtractionException(f"Failed to read TXT file {file_path}: {str(e)}") from e

        if not raw_bytes:
            raise ExtractionException(f"TXT file is empty: {file_path}")

        # Encoding detection fallback list
        encodings_to_try = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
        text = None
        detected_encoding = None

        for enc in encodings_to_try:
            try:
                text = raw_bytes.decode(enc)
                detected_encoding = enc
                break
            except (UnicodeDecodeError, TypeError):
                continue

        if text is None:
            raise ExtractionException(f"Unreadable TXT file encoding for {file_path}")

        lines = [line.strip() for line in text.splitlines() if line.strip()]
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        words = text.split()

        metadata = DocumentMetadata(
            file_type="txt",
            file_size_bytes=os.path.getsize(file_path),
            encoding=detected_encoding or "utf-8",
        )

        page_obj = Page(
            page_number=1,
            text=text,
            lines=lines,
            words=words,
            character_count=len(text),
            word_count=len(words),
            coordinates=[],
        )

        return TextDocument(
            file_path=file_path,
            file_type="txt",
            metadata=metadata,
            raw_text=text,
            pages=[page_obj],
            paragraphs=paragraphs if paragraphs else lines,
            lines=lines,
            words=words,
            character_count=len(text),
            word_count=len(words),
            page_count=1,
        )
