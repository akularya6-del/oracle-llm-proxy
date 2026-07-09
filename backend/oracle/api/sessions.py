from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.db.models.core import ResearchSession
from oracle.db.session import get_db

router = APIRouter(prefix="/sessions", tags=["sessions"])


class SessionCreate(BaseModel):
    query: str
    domain: str
    is_academic: bool = False


@router.post("/")
async def create_session(session_data: SessionCreate, db: AsyncSession = Depends(get_db)):
    """Create a new research session."""
    session = ResearchSession(query=session_data.query, domain=session_data.domain)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@router.get("/{session_id}")
async def get_session(session_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get status of a specific session."""
    stmt = select(ResearchSession).where(ResearchSession.id == session_id)
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session
