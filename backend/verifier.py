import re
import requests
from functools import lru_cache
from typing import Dict, Any
from nlp import similarity

def sent_tokenize(text: str) -> list[str]:
    """Simple sentence tokenizer replacement."""
    return [s.strip() for s in re.split(r'[.!?]+', text) if s.strip()]



# -----------------------------
# Constants / Enums
# -----------------------------
VERDICT = {
    "VERIFIED": "verified",
    "VERIFIED_ACADEMIC": "verified_academic",
    "UNVERIFIED": "unverified",
    "HALLUCINATED": "hallucinated",
    "UNKNOWN": "unknown",
    "ERROR": "error"
}

TRUSTED_PUBLISHERS = {
    "elsevier",
    "springer",
    "ieee",
    "wiley",
    "taylor & francis",
    "oxford university press",
    "cambridge university press"
}

IMPLICIT_CITATION_REGEX = re.compile(
    r'(doi\s*:|'
    r'nature\s+paper|'
    r'study\s+by|'
    r'research\s+by|'
    r'according\s+to\s+(a|the)\s+study|'
    r'paper\s+published\s+in)',
    re.I
)

def detect_implicit_citations(text: str):
    matches = []

    for m in IMPLICIT_CITATION_REGEX.finditer(text):
        start, end = m.span()

        # extract small context window
        context_start = max(0, start - 30)
        context_end = min(len(text), end + 30)

        matches.append({
            "match": m.group(),
            "start": start,
            "end": end,
            "context": text[context_start:context_end]
        })

    return matches

# -----------------------------
# Citation extraction
# -----------------------------
def extract_claims(text: str):
    sentences = sent_tokenize(text)

    claims = []
    for s in sentences:
        if len(s) < 20:
            continue
        claims.append(s.strip())

    return claims

def extract_citations(text: str):
    urls = re.findall(r'https?://\S+', text)
    dois = re.findall(r'10\.\d{4,9}/[-._;()/:A-Z0-9]+', text, re.I)
    return list(set(urls + dois))


def clean_citation(citation: str):
    return citation.strip().strip('\'"').rstrip(').,;')

def citation_summary(doi: str) -> str:

    data = verify_crossref(doi)
    if not data.get("ok"):
        return ""

    title = data.get("title") or ""
    publisher = data.get("publisher") or ""
    return f"{title}. Published by {publisher}."




# -----------------------------
# URL verification
# -----------------------------
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

def verify_url(url: str):
    # Try HEAD first
    try:
        r = requests.head(
            url,
            timeout=5,
            allow_redirects=True,
            headers=HEADERS
        )
        if r.status_code < 400:
            return {"ok": True}
    except:
        pass

    # Fallback to GET (streamed)
    try:
        r = requests.get(
            url,
            timeout=5,
            allow_redirects=True,
            stream=True,
            headers=HEADERS
        )
        return {"ok": r.status_code < 400}
    except requests.Timeout:
        return {"ok": False, "error": "timeout"}
    except Exception as e:
        return {"ok": False, "error": str(e)}




# -----------------------------
# DOI.org verification
# -----------------------------
def verify_doi_org(doi: str) -> Dict[str, Any]:
    try:
        r = requests.head(f"https://doi.org/{doi}", timeout=5, allow_redirects=True)
        return {"ok": r.status_code < 400}
    except requests.Timeout:
        return {"ok": False, "error": "timeout"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# -----------------------------
# CrossRef verification
# -----------------------------
@lru_cache(maxsize=512)
def verify_crossref(doi: str) -> Dict[str, Any]:
    try:
        r = requests.get(f"https://api.crossref.org/works/{doi}", timeout=5)
        if r.status_code != 200:
            return {"ok": False}

        data = r.json().get("message", {})
        publisher = data.get("publisher", "")
        title = data.get("title", [])

        return {
            "ok": True,
            "publisher": publisher,
            "title": title[0] if title else None
        }
    except requests.Timeout:
        return {"ok": False, "error": "timeout"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# -----------------------------
# Semantic Scholar verification
# -----------------------------
@lru_cache(maxsize=512)
def verify_semantic_scholar(doi: str) -> Dict[str, Any]:
    try:
        url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}"
        r = requests.get(url, timeout=5)
        return {"ok": r.status_code == 200}
    except requests.Timeout:
        return {"ok": False, "error": "timeout"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# -----------------------------
# Confidence helpers
# -----------------------------
def confidence_label(score: float) -> str:
    if score >= 0.85:
        return "High"
    if score >= 0.6:
        return "Medium"
    return "Low"


# -----------------------------
# Unified verification logic
# -----------------------------
def verify_citation(citation: str) -> Dict[str, Any]:
    citation = clean_citation(citation)

    evidence = {
        "url_reachable": False,
        "doi_resolves": False,
        "crossref": False,
        "semantic_scholar": False,
        "trusted_publisher": False
    }

    confidence = 0.0
    reason = ""

    # ---------- URL ----------
    if citation.startswith("http"):
        url_result = verify_url(citation)
        evidence["url_reachable"] = url_result.get("ok", False)

        if evidence["url_reachable"]:
            confidence = 0.9
            verdict = VERDICT["VERIFIED"]
            reason = "URL reachable"
        else:
            confidence = 0.1
            verdict = VERDICT["HALLUCINATED"]
            reason = url_result.get("error", "Broken or unreachable link")

        return {
            "citation": citation,
            "verdict": verdict,
            "confidence": confidence,
            "confidence_label": confidence_label(confidence),
            "evidence": evidence,
            "reason": reason
        }

    # ---------- DOI ----------
    if citation.startswith("10."):
        doi_result = verify_doi_org(citation)
        evidence["doi_resolves"] = doi_result.get("ok", False)

        if not evidence["doi_resolves"]:
            return {
                "citation": citation,
                "verdict": VERDICT["HALLUCINATED"],
                "confidence": 0.1,
                "confidence_label": "Low",
                "evidence": evidence,
                "reason": "DOI does not resolve via doi.org"
            }

        confidence += 0.4

        crossref_result = verify_crossref(citation)

        if crossref_result.get("ok"):
            evidence["crossref"] = True
            confidence += 0.4
            verdict = VERDICT["VERIFIED"]
            reason = "Verified via CrossRef"

        elif is_arxiv_doi(citation):
            # arXiv fallback
            evidence["semantic_scholar"] = True
            confidence += 0.35
            verdict = VERDICT["VERIFIED_ACADEMIC"]
            reason = "Verified as arXiv academic paper"

        else:
            verdict = VERDICT["UNVERIFIED"]
            reason = "DOI exists but CrossRef metadata unavailable"


        sem_result = verify_semantic_scholar(citation)
        if sem_result.get("ok"):
            evidence["semantic_scholar"] = True
            confidence += 0.2
            verdict = VERDICT["VERIFIED_ACADEMIC"]
            reason = "Verified via Semantic Scholar"

        # NLP confidence adjustment happens later
        confidence = round(min(confidence, 1.0), 2)


        return {
            "citation": citation,
            "verdict": verdict,
            "confidence": round(confidence, 2),
            "confidence_label": confidence_label(confidence),
            "evidence": evidence,
            "reason": reason
        }

    # ---------- Unknown ----------
    return {
        "citation": citation,
        "verdict": VERDICT["UNKNOWN"],
        "confidence": 0.3,
        "confidence_label": "Low",
        "evidence": evidence,
        "reason": "Unrecognized citation format"
    }

def semantic_support_score(claim: str, citations: list[str]) -> float:
    best = 0.0

    for c in citations:
        if not c.startswith("10."):
            continue

        summary = citation_summary(c)
        if not summary:
            continue

        score = similarity(claim, summary)
        best = max(best, score)

    return round(best, 3)


# -----------------------------
# Batch verification
# -----------------------------
def verify_citations(citations: list[str]):
    return [verify_citation(c) for c in citations]

# -----------------------------
# Hallucination risk heuristic
# -----------------------------
def hallucination_risk(
    claims: list[str],
    citations: list[str],
    implicit_hits: list[dict]
) -> int:
    """
    Returns a risk score between 0–100
    based on missing citations, implicit claims,
    and unsupported claims.
    """

    risk = 0

    # Strong claims but no citations
    if claims and not citations:
        risk += 40

    # Implicit citation language detected
    if implicit_hits:
        risk += 30

    # Claims that have no obvious citation nearby
    uncovered_claims = 0
    for claim in claims:
        if not any(c.lower() in claim.lower() for c in citations):
            uncovered_claims += 1

    if claims:
        risk += int((uncovered_claims / len(claims)) * 30)

    return min(risk, 100)

def is_arxiv_doi(doi: str) -> bool:
    return "arxiv" in doi.lower()

