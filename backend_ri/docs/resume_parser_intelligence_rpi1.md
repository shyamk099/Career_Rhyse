# Resume Parsing & Intelligence Engine (RPI Engine)

**Version:** 1.0

**Project:** Rhyse Resume Intelligence

**Status:** Architecture Design

---

# 1. Overview

The Resume Parsing & Intelligence Engine (RPI Engine) is the foundational component of the Rhyse Resume Intelligence Platform.

Its responsibility is to convert an unstructured resume into a standardized, structured, and enriched JSON object that can be consumed by all downstream intelligence modules.

The parser **does not calculate ATS scores**.

The parser **does not rewrite resumes**.

The parser is responsible for extracting every piece of information required by the ATS Engine, Resume Match Engine, Resume Quality Engine, AI Rewrite Engine, and future Career Intelligence modules.

The parser acts as the **Single Source of Truth (SSOT)** for the entire platform.

---

# 2. Goals

The Resume Parsing & Intelligence Engine must:

- Accept resumes in multiple formats
- Extract structured candidate information
- Detect resume layout
- Parse all resume sections
- Extract entities and technologies
- Build career timeline
- Calculate parsing confidence
- Generate ATS metadata
- Normalize data into a canonical JSON schema

Every downstream service must consume this JSON instead of reading the original PDF or DOCX.

---

# 3. Supported Input Formats

Version 1 supports:

- PDF (.pdf)
- Microsoft Word (.docx)
- Plain Text (.txt)

Future versions may support

- HTML
- LinkedIn Profile Export
- Europass XML
- JSON Resume Schema
- Image Resumes (OCR)

---

# 4. Final Output

The parser returns one standardized Resume JSON.

Example

Resume.pdf

↓

Resume Parsing & Intelligence Engine

↓

resume.json

This JSON becomes the only object used throughout the platform.

No downstream module should parse the PDF again.

---

# 5. High-Level Architecture

                Resume
                   │
                   ▼
           File Validation
                   │
                   ▼
          Document Loader
                   │
                   ▼
          Text Extraction
                   │
                   ▼
          Layout Analysis
                   │
                   ▼
         Section Detection
                   │
                   ▼
       Information Extraction
                   │
                   ▼
      Resume Intelligence Layer
                   │
                   ▼
      Resume Normalization
                   │
                   ▼
          Confidence Engine
                   │
                   ▼
             Resume JSON

---

# 6. Complete Processing Flow

Step 1

Resume Upload

Input

PDF

DOCX

TXT

↓

Step 2

File Validation

↓

Validate

- Supported format
- File size
- Empty document
- Password protection
- Corrupted file

↓

If validation fails

Return Error

↓

Else

Continue

↓

Step 3

Document Loading

Depending on file type

PDF

↓

PyMuPDF

↓

Fallback

pdfplumber

DOCX

↓

python-docx

TXT

↓

Raw Reader

↓

Step 4

Text Extraction

Extract

- Raw Text
- Page Information
- Coordinates (PDF)
- Paragraphs
- Reading Order

↓

Step 5

Layout Analysis

Detect

- Number of pages
- Number of columns
- Tables
- Images
- Header
- Footer
- Margins
- Fonts
- Text Blocks

Output

Resume Metadata

↓

Step 6

Section Detection

Identify

- Summary
- Skills
- Experience
- Projects
- Education
- Certifications
- Awards
- Publications
- Languages
- Interests

Each section becomes an independent object.

↓

Step 7

Entity Extraction

Extract

Candidate Information

- Name
- Email
- Phone
- LinkedIn
- GitHub
- Portfolio
- Location

↓

Step 8

Experience Parsing

Extract

Every Experience

Company

Designation

Employment Type

Location

Start Date

End Date

Duration

Current Employer

Responsibilities

Achievements

Technologies

Metrics

Leadership

↓

Step 9

Education Parsing

Extract

Degree

University

Graduation Year

GPA

Honors

↓

Step 10

Project Parsing

Extract

Project Name

Description

Technologies

Role

Duration

Impact

GitHub

Live URL

↓

Step 11

Certification Parsing

Extract

Certification

Organization

Issue Date

Expiry Date

Credential ID

↓

Step 12

Skill Extraction

Extract

Programming Languages

Frameworks

Databases

Cloud

DevOps

Testing

AI

Analytics

Soft Skills

Each skill stores

Name

Category

Confidence

Occurrences

Source

↓

Step 13

Timeline Analysis

Generate

Career Timeline

Promotion Detection

Career Growth

Employment Gaps

Years of Experience

Role Progression

↓

Step 14

Resume Intelligence

Generate

Career Level

Domain

Leadership Indicators

Action Verbs

Impact Metrics

Achievement Density

Section Completeness

↓

Step 15

ATS Metadata Generation

Generate metadata required by ATS Engine

Example

Pages

Columns

Tables

Images

Header

Footer

Section Order

Parsing Quality

ATS Safe Layout

↓

Step 16

Confidence Generation

Every extracted field receives

Confidence

Example

AWS

Confidence

98%

Experience

Confidence

94%

Company

Confidence

87%

Low confidence fields will be used later by the Clarification Engine.

↓

Step 17

Resume Normalization

All extracted information is converted into one canonical schema.

↓

Step 18

Return Resume JSON

Return one standardized Resume JSON object.

---

# 7. Responsibilities of the Parser

The parser IS responsible for

✓ Resume ingestion

✓ Parsing

✓ Information extraction

✓ Metadata generation

✓ Career timeline extraction

✓ Resume intelligence generation

✓ Confidence calculation

✓ Canonical JSON generation

The parser IS NOT responsible for

✗ ATS Score

✗ Resume Match

✗ Resume Rewrite

✗ Grammar Correction

✗ Resume Ranking

✗ Cover Letter

✗ Interview Questions

These modules consume the parser output.

---

# 8. Design Principles

The Resume Parsing Engine follows these principles.

## Principle 1

Parse Once.

Every module uses the same Resume JSON.

Never parse the PDF twice.

---

## Principle 2

Separation of Concerns.

Parser extracts information.

ATS evaluates.

Rewrite modifies.

Truth Validator verifies.

Each module has one responsibility.

---

## Principle 3

Normalization.

Different resume formats should always produce the same JSON schema.

Regardless of whether the user uploads

PDF

DOCX

TXT

The output format must remain identical.

---

## Principle 4

Extensibility.

Every parser stage should be replaceable without affecting downstream modules.

Example

Today

PyMuPDF

↓

Future

Azure Document Intelligence

Only the extractor changes.

Everything else remains the same.

---

## Principle 5

Open Source First.

Reuse mature open-source libraries wherever appropriate.

Build custom logic only when it creates competitive advantage.

---

# 9. Open Source Reuse Strategy

Instead of building every algorithm from scratch, Rhyse will integrate and improve proven open-source components.

| Component | Strategy |
|-----------|----------|
| PDF Extraction | PyMuPDF |
| PDF Fallback | pdfplumber |
| DOCX Parsing | python-docx |
| Entity Extraction | ResumeParser concepts |
| Resume Schema | OpenResume concepts |
| ATS Layout Rules | ATSResume concepts |
| NLP | spaCy 3.x |
| OCR (Future) | EasyOCR |

The competitive advantage comes from the Intelligence Layer, not from basic PDF parsing.

---

# 10. Future Consumers of Resume JSON

Once generated, the Resume JSON becomes the input for:

- ATS Compatibility Engine
- Resume Match Engine
- Resume Quality Engine
- Skill Gap Detection Engine
- Rewrite Planner
- AI Resume Rewrite Engine
- Truth Validation Engine
- Clarification Engine
- Interview Readiness Engine
- Confidence Engine
- LinkedIn Optimization
- Cover Letter Generator
- Career Intelligence Platform

Every future module must consume Resume JSON instead of directly parsing resume files.

---

# 11. Phase 1 Deliverable

The first milestone of the Resume Parsing & Intelligence Engine is complete when:

✓ PDF resumes are parsed

✓ DOCX resumes are parsed

✓ TXT resumes are parsed

✓ Structured Resume JSON is generated

✓ Resume metadata is generated

✓ Parsing confidence is generated

✓ Unit tests pass

✓ JSON schema remains consistent across all supported formats

At this stage, the parser is ready to be integrated with the ATS Engine.