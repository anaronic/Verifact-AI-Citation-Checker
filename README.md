# Problem Statement  
**PS-03: AI Hallucination and Citation Verification System**

Generative AI models frequently produce responses containing **fabricated, incomplete, or unverifiable citations** that appear credible but cannot be validated against trusted sources. This project aims to build a system that **detects, flags, and verifies citations in AI-generated text**, enabling users to clearly distinguish between verifiable references, hallucinated citations, and citation-like claims lacking proper identifiers.

---

# Project Name  
**VeriFactAI – AI Hallucination & Citation Verification Platform**

---

# Team Name  
**Team Vanaras**

---

# Deployed Link (optional)  
- **Frontend:** https://gfgbq-team-vanaras.vercel.app/
- **Backend API Docs:** https://gfgbq-team-vanaras.onrender.com/docs  

---

# 2-minute Demonstration Video Link  
https://<demo-video-link>

---

# PPT Link  
https://<ppt-link>

---

# Project Overview

VeriFactAI is an end-to-end AI trust platform designed to **evaluate the reliability of citations present in AI-generated text**.  
Instead of attempting claim-level fact checking, the system focuses on **citation validity**, which is a measurable and auditable signal of AI hallucination.

The platform extracts references such as URLs and DOIs, validates them using trusted academic metadata sources, assigns confidence scores with explainable evidence, and explicitly flags **implicit citation claims** (e.g., “a Nature paper”, “a study shows”) that lack verifiable identifiers.

The project is implemented as a deployable prototype with a scalable architecture suitable for future integration with advanced NLP and LLM-based verification techniques.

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

Access API docs at:

```
http://127.0.0.1:8000/docs
```

## Frontend (Local)

Open `frontend/index.html` in a web browser.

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

*(Add screenshots of the UI showing verified citations, hallucinated links, and implicit citation warnings)*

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

