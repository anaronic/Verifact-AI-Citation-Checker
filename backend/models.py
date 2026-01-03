from pydantic import BaseModel
from typing import List, Dict

class VerifyRequest(BaseModel):
    text: str

class CitationResult(BaseModel):
    citation: str
    verdict: str
    confidence: float
    reason: str

class ClaimResult(BaseModel):
    claim: str
    citations: List[str]
