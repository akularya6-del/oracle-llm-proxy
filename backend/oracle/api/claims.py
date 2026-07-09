from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.db.models.claims import Claim
from oracle.db.session import get_db

router = APIRouter(prefix="/claims", tags=["claims"])


@router.get("/{session_id}")
async def get_session_claims(session_id: UUID, db: AsyncSession = Depends(get_db)):
    """Retrieve all claims associated with a session."""
    stmt = select(Claim).where(Claim.session_id == session_id)
    result = await db.execute(stmt)
    claims = result.scalars().all()
    return claims
