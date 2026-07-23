# Resume Parsing & Intelligence Engine
# Part 2 – Implementation Design

Version: 1.0

Project: Rhyse Resume Intelligence

---

# 1. Purpose

This document describes the internal implementation of the Resume Parsing & Intelligence Engine.

Unlike the Architecture document, this document focuses on

- Folder Structure
- Python Modules
- Algorithms
- Processing Order
- Open Source Integration
- JSON Contracts

This document serves as the implementation blueprint for the parser.

---

# 2. Development Philosophy

The Resume Parser is NOT a collection of scripts.

It is an Engine.

Every module has exactly one responsibility.

Each module should be independently testable.

Every module returns structured Python objects.

The parser orchestrates all modules and finally generates one Resume JSON.

---

# 3. Folder Structure

resume_parser_engine/

│

├── main.py

├── config.py

├── requirements.txt

├── README.md

├── constants.py

│

├── extractors/

│ ├── pdf_extractor.py

│ ├── docx_extractor.py

│ ├── txt_extractor.py

│ └── ocr_extractor.py

│

├── analyzers/

│ ├── layout_analyzer.py

│ ├── section_detector.py

│ ├── timeline_analyzer.py

│ ├── impact_analyzer.py

│ ├── ats_metadata.py

│ └── confidence_engine.py

│

├── parsers/

│ ├── entity_parser.py

│ ├── experience_parser.py

│ ├── education_parser.py

│ ├── project_parser.py

│ ├── certification_parser.py

│ ├── skill_parser.py

│ └── summary_parser.py

│

├── intelligence/

│ ├── career_level.py

│ ├── leadership.py

│ ├── domain_detector.py

│ ├── action_verbs.py

│ └── resume_intelligence.py

│

├── adapters/

│ ├── pymupdf_adapter.py

│ ├── pdfplumber_adapter.py

│ ├── spacy_adapter.py

│ ├── resumeparser_adapter.py

│ ├── openresume_adapter.py

│ └── atsresume_adapter.py

│

├── normalizer/

│ ├── resume_schema.py

│ └── json_builder.py

│

├── models/

│ ├── candidate.py

│ ├── experience.py

│ ├── education.py

│ ├── project.py

│ ├── skill.py

│ ├── metadata.py

│ └── resume.py

│

├── utils/

│ ├── regex.py

│ ├── dates.py

│ ├── text.py

│ ├── logger.py

│ └── validators.py

│

├── tests/

│

├── samples/

│

└── docs/

---

# 4. Main Processing Pipeline

main.py controls the entire pipeline.

Resume

↓

Validate File

↓

Extract Text

↓

Analyze Layout

↓

Detect Sections

↓

Extract Candidate

↓

Extract Experience

↓

Extract Education

↓

Extract Projects

↓

Extract Certifications

↓

Extract Skills

↓

Analyze Timeline

↓

Generate Resume Intelligence

↓

Generate ATS Metadata

↓

Generate Confidence

↓

Normalize JSON

↓

Return Response

No business logic should exist inside main.py.

main.py only orchestrates modules.

---

# 5. Module Responsibilities

## 5.1 PDF Extractor

Input

PDF File

Responsibilities

Extract text

Extract page information

Extract coordinates

Preserve reading order

Reuse

PyMuPDF

Fallback

pdfplumber

Output

RawText

---

## 5.2 DOCX Extractor

Input

DOCX

Responsibilities

Read paragraphs

Read tables

Read hyperlinks

Output

RawText

Reuse

python-docx

---

## 5.3 Layout Analyzer

Input

Raw Text

Page Information

Responsibilities

Detect

Pages

Columns

Tables

Images

Header

Footer

Fonts

Margins

Output

LayoutMetadata

---

## 5.4 Section Detector

Responsibilities

Split resume into

Summary

Experience

Education

Projects

Skills

Certifications

Awards

Languages

Output

SectionMap

---

## 5.5 Entity Parser

Extract

Name

Email

Phone

LinkedIn

GitHub

Portfolio

Location

Output

Candidate

Reuse

ResumeParser concepts

spaCy

Regex

---

## 5.6 Experience Parser

Extract

Company

Designation

Employment Type

Start Date

End Date

Current Role

Responsibilities

Achievements

Metrics

Technologies

Output

Experience List

---

## 5.7 Education Parser

Extract

Degree

University

Graduation Year

GPA

Honors

Output

Education List

---

## 5.8 Project Parser

Extract

Project Name

Description

Technologies

Role

Duration

Impact

Output

Project List

---

## 5.9 Skill Parser

Extract

Programming

Cloud

DevOps

Database

AI

Testing

Soft Skills

Store

Occurrences

Category

Confidence

Source

---

## 5.10 Timeline Analyzer

Generate

Career Growth

Years Experience

Promotion

Employment Gaps

Role Progression

---

## 5.11 Resume Intelligence

Generate

Career Level

Leadership

Domain

Impact

Action Verbs

Strengths

Weaknesses

Section Completeness

---

## 5.12 ATS Metadata

Generate

ATS-specific metadata

Examples

Tables

Columns

Images

Fonts

Section Order

Parsing Quality

ATS Safe Layout

---

## 5.13 Confidence Engine

Every extracted object receives

Confidence

Example

Skill

98%

Company

92%

Project

87%

Low confidence values are stored for future clarification.

---

## 5.14 Resume Normalizer

Convert all extracted objects into

Canonical Resume JSON

Every downstream module consumes this object.

---

# 6. Open Source Integration Strategy

We will NOT fork repositories.

Instead, adapters will isolate external code.

Repository

ResumeParser

Reuse

Entity extraction

Basic experience extraction

Repository

OpenResume

Reuse

Resume schema

Section organization

Parser architecture

Repository

ATSResume

Reuse

ATS layout validation ideas

No downstream module should directly call open-source code.

Only adapters can communicate with external implementations.

---

# 7. Execution Order

1 Validate File

2 Extract Text

3 Analyze Layout

4 Detect Sections

5 Parse Candidate

6 Parse Experience

7 Parse Education

8 Parse Projects

9 Parse Certifications

10 Parse Skills

11 Analyze Timeline

12 Generate Intelligence

13 Generate ATS Metadata

14 Generate Confidence

15 Normalize Resume

16 Return JSON

---

# 8. Output Contract

Every successful execution returns

Resume JSON

Every failed execution returns

Error JSON

Parser never returns partial data.

---

# 9. Testing Strategy

Each parser module has

Unit Tests

Each extractor has

Sample Documents

Every sample resume produces

Expected JSON

Regression tests ensure parser accuracy does not decrease.

---

# 10. Phase 1 Scope

Phase 1 includes

✓ PDF Parsing

✓ DOCX Parsing

✓ TXT Parsing

✓ Resume JSON

✓ ATS Metadata

✓ Resume Intelligence

✓ Confidence Generation

No ATS Scoring

No Resume Match

No AI Rewrite

No LLM

No Resume Optimization

The goal of Phase 1 is to produce the highest quality Resume JSON possible.

This JSON becomes the foundation for every future intelligence engine in Rhyse.
