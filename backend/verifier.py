import re
import socket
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
    # Lightweight normalization to recover URLs/DOIs split by line breaks
    norm = normalize_citation_text(text)

    urls = re.findall(r'https?://[^\s)\]\[\"\']+', norm)
    dois = re.findall(r'10\.\d{4,9}/[-._;()/:A-Z0-9]+', norm, re.I)
    return list(dict.fromkeys(urls + dois))


def normalize_citation_text(text: str) -> str:
    """Normalize text to recover URLs/DOIs that were split across line breaks or whitespace.

    This function performs minimal, safe transformations:
    - Fixes common splits like "https:\n//example.com" or "https: //example.com" -> "https://example.com"
    - Joins DOI fragments split by whitespace: "10.1000 / xyz" -> "10.1000/xyz"
    - Collapses accidental spaces inside URL/DOI tokens
    """
    # unify line endings
    t = text.replace('\r\n', '\n').replace('\r', '\n')

    # Join URL/DOI fragments split across a newline when the following
    # fragment looks like a domain part (contains a dot) or a DOI suffix.
    def _join_newline_fragments(m):
        a = m.group(1)
        b = m.group(2)
        # if second fragment looks like a domain or contains a slash or is short numeric suffix, join
        if '.' in b or '/' in b or (len(b) <= 4 and b.isalnum()):
            return a + b
        return a + '\n' + b

    # Patterns like 'https://openr\n eview.net' -> join
    t = re.sub(r'(https?:\/\/[^\s\n]{3,})\n\s*([^\s\n]{2,})', _join_newline_fragments, t, flags=re.I)
    # Patterns like '10.1038/\ns4' or '10.1038\n/s4'
    t = re.sub(r'(10\.\d{2,9}(?:/[^\s\n]*)?)\n\s*([^\s\n]+)', _join_newline_fragments, t, flags=re.I)

    # Remove whitespace between protocol and slashes: 'https: //' -> 'https://' and 'http: //' -> 'http://'
    t = re.sub(r'(https?:)\s*\/\s*\/', r'\1//', t, flags=re.I)

    # Join tokens where 'https://' is followed by whitespace before the host
    t = re.sub(r'(https?:\/\/)\s+([^\s]+)', r'\1\2', t, flags=re.I)

    # Fix common broken 'http' with space like 'http ://' or 'https : //'
    t = re.sub(r'http\s*:\s*\/\s*\/', 'http://', t, flags=re.I)
    t = re.sub(r'https\s*:\s*\/\s*\/', 'https://', t, flags=re.I)

    # Join DOI parts split by whitespace: '10.1234 /abcd' -> '10.1234/abcd'
    t = re.sub(r'(10\.\d{2,9})\s*/\s*([^\s,;\)]+)', r'\1/\2', t, flags=re.I)

    # Remove accidental spaces inside URLs (e.g., 'example. com' -> 'example.com') only within URL-like spans
    # A simple heuristic: remove spaces that occur between letters/digits and dots/slashes inside tokens starting with http
    def _collapse_url_spaces(m):
        s = m.group(0)
        return re.sub(r'\s+', '', s)

    t = re.sub(r'https?:\/\/[^\s\n]{0,500}', _collapse_url_spaces, t, flags=re.I)

    return t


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
        status = r.status_code
        if status < 400:
            return {"ok": True, "status_code": status}
        else:
            return {"ok": False, "status_code": status}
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
        status = r.status_code
        return {"ok": status < 400, "status_code": status}
    except requests.Timeout:
        return {"ok": False, "error_code": "timeout", "error_message": "Request timed out"}
    except requests.ConnectionError as e:
        msg = str(e)
        # Common DNS/name resolution patterns
        if "getaddrinfo" in msg or "Name or service not known" in msg or "Failed to establish a new connection" in msg:
            return {"ok": False, "error_code": "name_resolution", "error_message": "Host could not be resolved (DNS error)"}
        return {"ok": False, "error_code": "connection_error", "error_message": "Network connection error"}
    except Exception as e:
        # Generic fallback
        return {"ok": False, "error_code": "network_error", "error_message": "Network error while checking URL"}




# -----------------------------
# DOI.org verification
# -----------------------------
def verify_doi_org(doi: str) -> Dict[str, Any]:
    try:
        r = requests.head(f"https://doi.org/{doi}", timeout=5, allow_redirects=True)
        return {"ok": r.status_code < 400}
    except requests.Timeout:
        return {"ok": False, "error_code": "timeout", "error_message": "DOI resolution timed out"}
    except requests.ConnectionError as e:
        msg = str(e)
        if "getaddrinfo" in msg or "Name or service not known" in msg:
            return {"ok": False, "error_code": "name_resolution", "error_message": "DOI host could not be resolved (DNS error)"}
        return {"ok": False, "error_code": "connection_error", "error_message": "Network connection error when resolving DOI"}
    except Exception:
        return {"ok": False, "error_code": "network_error", "error_message": "Network error while resolving DOI"}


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
        return {"ok": False, "error_code": "timeout", "error_message": "CrossRef request timed out"}
    except requests.ConnectionError as e:
        msg = str(e)
        if "getaddrinfo" in msg or "Name or service not known" in msg:
            return {"ok": False, "error_code": "name_resolution", "error_message": "Could not reach CrossRef (DNS error)"}
        return {"ok": False, "error_code": "connection_error", "error_message": "Network connection error to CrossRef"}
    except Exception:
        return {"ok": False, "error_code": "network_error", "error_message": "Network error while contacting CrossRef"}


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
        return {"ok": False, "error_code": "timeout", "error_message": "Semantic Scholar request timed out"}
    except requests.ConnectionError as e:
        msg = str(e)
        if "getaddrinfo" in msg or "Name or service not known" in msg:
            return {"ok": False, "error_code": "name_resolution", "error_message": "Could not reach Semantic Scholar (DNS error)"}
        return {"ok": False, "error_code": "connection_error", "error_message": "Network connection error to Semantic Scholar"}
    except Exception:
        return {"ok": False, "error_code": "network_error", "error_message": "Network error while contacting Semantic Scholar"}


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
        status_code = url_result.get("status_code", 0)

        if evidence["url_reachable"]:
            # Distribute confidence across range: 200-299 = 0.85-0.95
            if 200 <= status_code < 300:
                confidence = 0.85 + (status_code - 200) * 0.001
            else:
                confidence = 0.75
            verdict = VERDICT["VERIFIED"]
            reason = f"URL reachable (HTTP {status_code})"
        else:
            # Distribute hallucination across range: 0.05-0.25
            if 400 <= status_code < 500:
                confidence = 0.15  # Client error
            elif status_code >= 500:
                confidence = 0.25  # Server error (might come back online)
            else:
                confidence = 0.05  # Timeout/unreachable
            
            verdict = VERDICT["HALLUCINATED"]
            # Prefer friendly error messages when available
            if url_result.get("error_message"):
                reason = url_result.get("error_message")
            else:
                reason = url_result.get("error", f"Broken or unreachable link (HTTP {status_code if status_code else 'timeout'})")

        return {
            "citation": citation,
            "verdict": verdict,
            "confidence": round(confidence, 2),
            "confidence_label": confidence_label(confidence),
            "evidence": evidence,
            "reason": reason
        }

    # ---------- DOI ----------
    if citation.startswith("10."):
        doi_result = verify_doi_org(citation)
        evidence["doi_resolves"] = doi_result.get("ok", False)

        if not evidence["doi_resolves"]:
            # Use friendly DOI error message when present
            doi_err_msg = doi_result.get("error_message") or doi_result.get("error")
            return {
                "citation": citation,
                "verdict": VERDICT["HALLUCINATED"],
                "confidence": 0.05,
                "confidence_label": "Low",
                "evidence": evidence,
                "reason": doi_err_msg or "DOI does not resolve via doi.org"
            }

        confidence = 0.45  # Base score for DOI resolution

        crossref_result = verify_crossref(citation)

        if crossref_result.get("ok"):
            evidence["crossref"] = True
            confidence += 0.35  # Strong signal: official metadata
            verdict = VERDICT["VERIFIED"]
            reason = "Verified via CrossRef"

        elif is_arxiv_doi(citation):
            # arXiv fallback
            evidence["semantic_scholar"] = True
            confidence += 0.30
            verdict = VERDICT["VERIFIED_ACADEMIC"]
            reason = "Verified as arXiv academic paper"

        else:
            verdict = VERDICT["UNVERIFIED"]
            confidence += 0.15  # Weak signal: DOI resolves but no metadata
            reason = "DOI exists but CrossRef metadata unavailable"

        sem_result = verify_semantic_scholar(citation)
        if sem_result.get("ok"):
            evidence["semantic_scholar"] = True
            confidence += 0.15  # Additional validation from Semantic Scholar
            verdict = VERDICT["VERIFIED_ACADEMIC"]
            reason = "Verified via Semantic Scholar"

        # Cap at 0.95 for DOIs
        confidence = round(min(confidence, 0.95), 2)

        return {
            "citation": citation,
            "verdict": verdict,
            "confidence": confidence,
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

