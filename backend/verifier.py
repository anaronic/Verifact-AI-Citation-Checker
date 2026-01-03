import re
import requests

# very simple citation extraction (MVP)
def extract_citations(text: str):
    # URLs
    urls = re.findall(r'https?://\S+', text)

    # DOI pattern
    dois = re.findall(r'10\.\d{4,9}/[-._;()/:A-Z0-9]+', text, re.I)

    return list(set(urls + dois))


def verify_url(url: str):
    try:
        r = requests.head(url, timeout=5, allow_redirects=True)
        return r.status_code < 400
    except:
        return False


def verify_crossref(doi: str):
    url = f"https://api.crossref.org/works/{doi}"
    r = requests.get(url)
    return r.status_code == 200


def verify_citation(citation: str):
    # URL check
    if citation.startswith("http"):
        ok = verify_url(citation)
        return {
            "status": "verified" if ok else "hallucinated",
            "confidence": 0.9 if ok else 0.1,
            "reason": "URL reachable" if ok else "Broken or unreachable link"
        }

    # DOI check
    if citation.startswith("10."):
        ok = verify_crossref(citation)
        return {
            "status": "verified" if ok else "hallucinated",
            "confidence": 0.85 if ok else 0.15,
            "reason": "Found in CrossRef" if ok else "DOI not found in CrossRef"
        }

    return {
        "status": "unknown",
        "confidence": 0.3,
        "reason": "Unrecognized citation format"
    }
