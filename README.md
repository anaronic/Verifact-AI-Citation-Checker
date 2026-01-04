# Problem Statement  
**PS-03: AI Hallucination and Citation Verification System**

Generative AI models frequently produce responses containing **fabricated, incomplete, or unverifiable citations** that appear credible but cannot be validated against trusted sources. This project aims to build a system that **detects, flags, and verifies citations in AI-generated text**, enabling users to clearly distinguish between verifiable references, hallucinated citations, and citation-like claims lacking proper identifiers.

---

# Project Name  
**VeriFact – AI Hallucination & Citation Verification Platform**

---

# Team Name  
**Team Vanaras**

---

# Deployed Link 
- **Frontend:** https://gfgbq-team-vanaras.vercel.app/
- **Backend API Docs:** https://gfgbq-team-vanaras.onrender.com/docs  

---

# 2-minute Demonstration Video Link  (Unlisted)
https://youtu.be/ffK4y66ksVs

---

# PPT Link  
https://tinyurl.com/2wyxataw

---

# Project Overview

VeriFact is an end-to-end AI trust prototype that evaluates the reliability of citations found in AI-generated text by focusing on citation validity rather than full claim-level fact-checking.

Recent additions implemented in this fork (highlighted):
- File upload support for `.txt`, `.pdf`, and `.docx` inputs with lightweight parsing (PyPDF2 / python-docx) and multipart upload handling.
- A unified `POST /upload` endpoint that extracts text from documents and reuses the verification pipeline.
- Robust extraction normalization heuristics to rejoin line-broken or fragmented URLs and DOIs (reduces malformed host verification attempts).
- Frontend UX improvements: clickable citation links with labels (Website/Paper), highlighted source text (green/orange/red) for verified/unverified/hallucinated citations, and an analytics dashboard.
- Export and sharing: JSON/CSV export of results, per-citation copy-to-clipboard, client-side filtering, and result summarization.
- Lightweight NLP: removed heavy NLTK usage in favor of a small sentence-transformer embedding model and regex-based tokenization to keep runtime and installs minimal.

The system still extracts references (URLs and DOIs), validates them via public academic metadata services, assigns confidence scores with explainable evidence, and flags implicit citation phrasing (e.g., “a Nature paper”) that lacks identifiers.

---

# Key Features

- Extracts URLs and DOIs from AI-generated text  
- Verifies URLs for validity and reachability (with real-world HTTP handling)  
- Validates DOIs using trusted academic metadata sources (CrossRef)  
- Checks academic indexing via Semantic Scholar  
- Flags hallucinated, broken, or unverifiable citations  
- Detects and highlights **implicit citation claims without DOIs or URLs**  
- Assigns confidence scores with clear, evidence-based explanations  
- Clean and simple web-based interface for demonstration and evaluation  

Additional implemented features (UX & pipeline):
- Document upload and parsing for `.txt`, `.pdf`, `.docx` files (handles common PDF/DOCX fragmentation issues)
- Highlighted text view that color-codes citations by verification status
- Dashboard statistics (total / verified / hallucinated / unverified) and a computed hallucination risk score
- Export results to JSON and CSV, copy individual citation evidence to clipboard, and client-side filters to focus on verified/hallucinated/unverified items
- Safer network verification by skipping obviously malformed tokens and repairing common DOI/URL fragments before attempting resolution

---

# Architecture

```

Client (HTML + JavaScript)
↓
FastAPI Backend
↓
Citation Extraction & Verification Engine
↓
Public Academic Metadata APIs (CrossRef, Semantic Scholar)

```

---

# Tech Stack

## Frontend
- HTML  
- CSS  
- Vanilla JavaScript  
- Deployed on **Vercel**

## Backend
- Python  
- FastAPI  
- REST APIs  
- Deployed on **Render**

## Backend
- Python
- FastAPI
- REST APIs
- Document parsing: `PyPDF2`, `python-docx`
- Multipart uploads: `python-multipart`
- Lightweight NLP: `sentence-transformers` (small model), regex-based sentence splitting (NLTK removed)
- Deployed on **Render**

## External Services
- CrossRef API (DOI verification)  
- Semantic Scholar API (academic indexing)  
- HTTP-based URL validation  

---

# Project Structure

```

.
├── backend
│   ├── main.py        # FastAPI application and API routes
│   ├── verifier.py    # Citation extraction, verification, and scoring logic
│   ├── models.py      # Request schemas
│   └── requirements.txt
│
└── frontend
└── index.html     # Frontend user interface

````

---

# Setup and Installation Instructions

## Backend (Local)

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
````

Access API docs at (deployed):

```
https://gfgbq-team-vanaras.onrender.com/docs
```

## Frontend (deployed)

```
gfgbq-team-vanaras.vercel.app
```

---

# Usage Instructions

1. Paste AI-generated text into the input box
2. Click **Verify**
3. View verification results for detected references:

   * **Verified** (valid and indexed)
   * **Unverified / Partially verified**
   * **Hallucinated or broken**
   * **Implicit citation claims without identifiers**
4. Review confidence scores, evidence, and explanatory context

---

# Screenshots

### Core Interface
![Basics](screenshots/basics.jpeg)
![Buttons & Actions](screenshots/buttons.jpeg)

### Processing & Results
![Loading State](screenshots/loading.jpeg)
![Verification Results](screenshots/results.jpeg)

### Insights & Export
![Dashboard](screenshots/dashboard.jpeg)
![Export Options](screenshots/exports.jpeg)

### Error Handling
![Import Error](screenshots/import%20error.jpeg)


---

# Important Notes

* Google Scholar does **not** provide a public API and is not scraped.
* Academic verification relies on **trusted, publicly available metadata sources** such as CrossRef and Semantic Scholar.
* No scraping or private data access is performed.
* The system **does not guess or invent citations**.
* This project is a prototype intended for research, education, and hackathon demonstration purposes.

---

# Future Scope

* Severity scoring for implicit citation claims
* Claim-level factual verification
* LLM-assisted reasoning with evidence grounding
* PDF and document citation validation
* Verification history and analytics dashboard
* Browser extension for real-time AI output checks

---

# License

This project is developed for educational and hackathon use.

