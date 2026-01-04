from fastapi import FastAPI, UploadFile, File, HTTPException
import tempfile
import os
from typing import Optional
from fastapi.middleware.cors import CORSMiddleware
from models import VerifyRequest
from verifier import (
    extract_citations,
    verify_citation,
    detect_implicit_citations,
    extract_claims,
    hallucination_risk,
    semantic_support_score
)



app = FastAPI(
    title="AI Hallucination & Citation Verifier",
    version="1.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def health():
    return {
        "status": "ok",
        "service": "AI Citation Verifier"
    }

def analyze_text(text: str):
    citations = extract_citations(text)
    implicit_hits = detect_implicit_citations(text)
    claims = extract_claims(text)

    citation_results = [verify_citation(c) for c in citations]

    # NLP-based confidence calibration with wider distribution
    for r in citation_results:
        base = r["confidence"]
        best_support = 0.0
        
        if r["citation"].startswith("10.") and claims:
            support_scores = [
                semantic_support_score(claim, [r["citation"]])
                for claim in claims
            ]
            best_support = max(support_scores) if support_scores else 0.0

        # Wider distribution: apply support score to spread results
        if best_support > 0:
            if r["verdict"] in ["verified", "verified_academic"]:
                adjusted = base + (best_support * 0.15)
            else:
                adjusted = base + (best_support * 0.20)
        else:
            adjusted = base

        if r["verdict"] == "hallucinated":
            adjusted = max(adjusted, 0.02)
            adjusted = min(adjusted, 0.35)
        elif r["verdict"] == "unverified":
            adjusted = max(adjusted, 0.35)
            adjusted = min(adjusted, 0.70)
        elif r["verdict"] == "verified_academic":
            adjusted = max(adjusted, 0.65)
        else:
            adjusted = max(adjusted, 0.75)

        r["confidence"] = round(min(adjusted, 0.98), 2)

    risk = hallucination_risk(claims, citations, implicit_hits)

    return {
        "summary": {
            "total_claims": len(claims),
            "total_citations": len(citations),
            "hallucination_risk": risk
        },
        "implicit_citations": implicit_hits,
        "results": citation_results
    }


@app.post("/verify")
def verify_text(req: VerifyRequest):
    return analyze_text(req.text)


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    filename = file.filename or "upload"
    ext = os.path.splitext(filename)[1].lower()
    data = await file.read()

    text: Optional[str] = None

    try:
        if ext == ".txt":
            text = data.decode("utf-8", errors="ignore")
        elif ext == ".pdf":
            try:
                from PyPDF2 import PdfReader
                reader = PdfReader(data)
                pages = []
                for p in reader.pages:
                    pages.append(p.extract_text() or "")
                text = "\n".join(pages)
            except Exception:
                # fallback: save then read
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(data)
                    tmp_path = tmp.name
                try:
                    from PyPDF2 import PdfReader
                    reader = PdfReader(tmp_path)
                    pages = [p.extract_text() or "" for p in reader.pages]
                    text = "\n".join(pages)
                finally:
                    os.unlink(tmp_path)
        elif ext in (".docx", ".doc"):
            try:
                import docx
                from io import BytesIO
                doc = docx.Document(BytesIO(data))
                text = "\n".join([p.text for p in doc.paragraphs])
            except Exception:
                raise HTTPException(status_code=400, detail="Failed to parse DOCX file")
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if not text:
        raise HTTPException(status_code=400, detail="No text extracted from file")

    return analyze_text(text)

