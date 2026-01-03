from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from models import VerifyRequest
from verifier import extract_citations, verify_citation, detect_implicit_citations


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

    results = [verify_citation(c) for c in citations]

    return {
        "total_citations": len(citations),
        "verified": sum(
            1 for r in results
            if r["verdict"] in {"verified", "verified_academic"}
        ),
        "hallucinated": sum(
            1 for r in results
            if r["verdict"] == "hallucinated"
        ),
        "implicit_citations": implicit_hits,
        "results": results
    }

