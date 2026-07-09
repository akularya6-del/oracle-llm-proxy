from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.db.session import get_db

router = APIRouter(prefix="/research", tags=["research"])


@router.post("/{session_id}/start")
async def start_research(session_id: str, db: AsyncSession = Depends(get_db)):
    """Starts the LangGraph workflow for a session."""
    # This would invoke graph.invoke() asynchronously or via a task queue
    return {"status": "started", "session_id": session_id}


@router.get("/{session_id}/status")
async def get_research_status(session_id: str, db: AsyncSession = Depends(get_db)):
    """Poll the current state of the LangGraph execution."""
    return {"status": "running", "current_phase": "market_estimation"}
