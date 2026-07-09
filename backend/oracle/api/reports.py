from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oracle.config import get_settings
from oracle.db.models.core import ResearchSession
from oracle.db.session import get_db

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/{session_id}", name="get_session_report")
async def get_session_report(session_id: UUID, db: AsyncSession = Depends(get_db)):
    """Retrieve the final synthesized report for a session."""
    import aiofiles

    stmt = select(ResearchSession).where(ResearchSession.id == session_id)
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()

    if not session or not session.report_path:
        raise HTTPException(status_code=404, detail="Report not found or not finished")

    reports_dir = (Path(get_settings().app.ORACLE_DATA_DIR) / "reports").resolve()
    report_path = Path(session.report_path).resolve()
    if not report_path.is_relative_to(reports_dir):
        raise HTTPException(status_code=403, detail="Report path is outside reports directory")

    try:
        async with aiofiles.open(report_path) as f:
            content = await f.read()
        return {"report": content}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Report file not found")
