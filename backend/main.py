from fastapi import FastAPI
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

@app.post("/verify")
def verify_text(req: VerifyRequest):
    citations = extract_citations(req.text)
    implicit_hits = detect_implicit_citations(req.text)
    claims = extract_claims(req.text)

    citation_results = [verify_citation(c) for c in citations]

    # 🔹 NLP-based confidence calibration
    for r in citation_results:
        if r["citation"].startswith("10.") and claims:
            support_scores = [
                semantic_support_score(claim, [r["citation"]])
                for claim in claims
            ]
            best_support = max(support_scores) if support_scores else 0.0

            base = r["confidence"]

            adjusted = (0.7 * base) + (0.3 * best_support)

            # academic sanity floor
            if r["verdict"] == "verified_academic":
                adjusted = max(adjusted, 0.65)

            r["confidence"] = round(adjusted, 2)
            
            # weighted confidence: heuristics dominate, NLP refines
            r["confidence"] = round(
                (0.7 * r["confidence"]) + (0.3 * best_support),
                2
            )

            r["reason"] += f" | Semantic support score: {best_support}"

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

