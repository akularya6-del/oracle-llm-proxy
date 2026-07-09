from uuid import UUID

from pydantic import BaseModel


class ClaimVerificationResult(BaseModel):
    claim_id: UUID
    verdict: str
    rationale: str


class AgentResponse(BaseModel):
    content: str
    tokens_used: int
    cost: float
