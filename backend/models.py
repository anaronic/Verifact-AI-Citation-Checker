from pydantic import BaseModel
from typing import List

class VerifyRequest(BaseModel):
    text: str

class CitationResult(BaseModel):
    citation: str
    status: str
    confidence: float
    reason: str
