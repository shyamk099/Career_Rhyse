"""
DOCX Extractor Implementation using python-docx.
"""

import os
from typing import List, Dict, Any
from ..interfaces.extractor import IExtractor
from ..models.document import TextDocument, Page, DocumentMetadata
from ..exceptions import ExtractionException
from ..utils.logger import setup_logger

logger = setup_logger("RPI.DocxExtractor")

class DocxExtractor(IExtractor):
    """DOCX text, table, paragraph, hyperlink, and metadata extractor."""

    def extract(self, file_path: str) -> TextDocument:
        """Extract text and structure from Microsoft Word (.docx) document."""
        logger.info(f"Extracting text from DOCX: {file_path}")
        
        try:
            import docx
        except ImportError as e:
            raise ExtractionException("python-docx package is required for DOCX extraction") from e

        try:
            doc = docx.Document(file_path)
        except Exception as e:
            raise ExtractionException(f"Unreadable or corrupted DOCX file: {str(e)}") from e

        paragraphs: List[str] = []
        all_lines: List[str] = []
        all_words: List[str] = []
        tables_data: List[List[List[str]]] = []
        headers: List[str] = []
        footers: List[str] = []
        hyperlinks: List[str] = []

        # Extract headers and footers from sections
        for section in doc.sections:
            if section.header and section.header.paragraphs:
                for hp in section.header.paragraphs:
                    if hp.text.strip():
                        headers.append(hp.text.strip())
            if section.footer and section.footer.paragraphs:
                for fp in section.footer.paragraphs:
                    if fp.text.strip():
                        footers.append(fp.text.strip())

        # Extract Paragraphs & Hyperlinks
        for p in doc.paragraphs:
            text = p.text.strip()
            if text:
                paragraphs.append(text)
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                all_lines.extend(lines)
                all_words.extend(text.split())

            # Extract Hyperlinks embedded in paragraph runs
            for rel in p._element.xpath('.//w:hyperlink'):
                r_id = rel.get(docx.oxml.ns.qn('r:id'))
                if r_id and r_id in p.part.rels:
                    url = p.part.rels[r_id].target_ref
                    if url:
                        hyperlinks.append(url)

        # Extract Tables
        for table in doc.tables:
            table_content: List[List[str]] = []
            for row in table.rows:
                row_content = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_content:
                    table_content.append(row_content)
                    cell_text = " | ".join(row_content)
                    all_lines.append(cell_text)
                    all_words.extend(cell_text.split())
            if table_content:
                tables_data.append(table_content)

        full_raw_text = "\n".join(paragraphs + all_lines)

        # Extract Core Properties
        core_props = doc.core_properties
        title = core_props.title if core_props.title else None
        author = core_props.author if core_props.author else None
        created = str(core_props.created) if core_props.created else None

        metadata = DocumentMetadata(
            title=title,
            author=author,
            creation_date=created,
            file_type="docx",
            file_size_bytes=os.path.getsize(file_path),
            encoding="utf-8",
            custom_properties={
                "headers": headers,
                "footers": footers,
                "hyperlinks": hyperlinks,
                "table_count": len(tables_data),
            },
        )

        page_obj = Page(
            page_number=1,
            text=full_raw_text,
            lines=all_lines,
            words=all_words,
            character_count=len(full_raw_text),
            word_count=len(all_words),
            coordinates=[],
        )

        return TextDocument(
            file_path=file_path,
            file_type="docx",
            metadata=metadata,
            raw_text=full_raw_text,
            pages=[page_obj],
            paragraphs=paragraphs,
            lines=all_lines,
            words=all_words,
            character_count=len(full_raw_text),
            word_count=len(all_words),
            page_count=1,
        )
