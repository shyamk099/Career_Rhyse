# Resume Parsing & Intelligence Engine (RPI Engine)

## Purpose
The Resume Parsing & Intelligence Engine (RPI Engine) is the foundational component of the Rhyse Resume Intelligence Platform. It converts unstructured resumes (PDF, DOCX, TXT) into a standardized, canonical JSON object serving as the Single Source of Truth (SSOT) for all downstream intelligence modules.

## Architecture & Design Principles
- **Public API Isolation**: Only `ResumeParser` is exposed. Internal extractors, parsers, and analyzers remain hidden.
- **Canonical Schema**: Normalizes all resume inputs into a single, strongly-typed JSON schema.
- **Single Responsibility Principle**: Every step in the parsing pipeline is an isolated, testable component adhering to strict interfaces (`IExtractor`, `IParser`, `IAnalyzer`, `IBuilder`).
- **No Direct Open Source Leaks**: Open source integrations are isolated behind internal adapters.

## Directory Structure
```
rpi/
├── __init__.py           # Exposes ResumeParser & Custom Exceptions
├── config.py             # Config settings (Input/Output paths, Log Levels)
├── parser.py             # Public ResumeParser facade
├── pipeline.py           # 17-stage pipeline orchestrator
├── constants.py          # Version & encoding constants
├── README.md             # Architecture documentation
├── requirements.txt      # Dependencies
├── adapters/             # Open source isolation wrappers
├── analyzers/            # Layout, Timeline, Impact, ATS & Confidence analyzers
├── builders/             # Resume model assembly
├── exceptions/           # Custom exception definitions
├── extractors/           # PDF, DOCX, TXT, OCR extractors
├── intelligence/         # Career level, Leadership, Domain intelligence
├── interfaces/           # Abstract Base Classes (IExtractor, IParser, etc.)
├── models/               # Strongly-typed dataclasses for canonical JSON schema
├── normalizer/           # JSON builder & Schema validator
├── parsers/              # Sub-section parsers (Entity, Experience, Skill, etc.)
├── utils/                # Loggers, Validators, Timing decorators, File detectors
├── tests/                # Test suite
└── examples/             # Code usage examples
```

## Complete Processing Flow
1. **Validate File** -> Checks existence, extension, and file size limits.
2. **Document Loader** -> Selects appropriate format extractor.
3. **Text Extraction** -> Extracts text and metadata structure.
4. **Layout Analysis** -> Detects columns, tables, headers, footers, and margins.
5. **Section Detection** -> Partitions text into standard sections.
6. **Entity Parsing** -> Parses candidate name, contact, and URLs.
7. **Experience Parsing** -> Parses employment history, roles, dates, and achievements.
8. **Education Parsing** -> Parses degrees, institutions, and dates.
9. **Project Parsing** -> Extracts projects, technologies, and links.
10. **Certification Parsing** -> Extracts credentials and issuers.
11. **Skill Parsing** -> Extracts competencies, categories, and occurrences.
12. **Timeline Analysis** -> Computes total experience, tenure, and growth metrics.
13. **Resume Intelligence** -> Computes career level, domain, leadership, and action verbs.
14. **ATS Metadata** -> Generates layout compatibility metadata for ATS engine.
15. **Confidence Generation** -> Assigns confidence scores to parsed sections.
16. **Resume Builder** -> Assembles components into canonical `Resume` model.
17. **Return Resume JSON** -> Serializes and returns canonical JSON dict.

## Public API Usage
```python
from rpi import ResumeParser

parser = ResumeParser()
resume_json = parser.parse("path/to/resume.pdf")

print("Candidate Name:", resume_json["candidate"]["full_name"]["value"])
print("Schema Version:", resume_json["metadata"]["schema_version"])
```

## How to Run Main Pipeline Skeleton
From `backend_ri`:
```bash
python main.py
```
