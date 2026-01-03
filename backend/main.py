from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from models import VerifyRequest
from verifier import extract_citations, verify_citation

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def health():
    return {"status": "AI Citation Verifier running"}

@app.post("/verify")
def verify_text(req: VerifyRequest):
    citations = extract_citations(req.text)

    results = []
    for c in citations:
        verdict = verify_citation(c)
        results.append({
            "citation": c,
            **verdict
        })

    return {
        "total_citations": len(citations),
        "results": results
    }
