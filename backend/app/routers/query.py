import logging
from typing import List
from fastapi import APIRouter, Depends
from app.database import SessionLocal
from app.schemas import QueryRequest, QueryResponse, QueryHistoryOut
from app.models import User, QueryHistory
from app.core.security import get_current_user
from app.core.rate_limit import limit_query
from app.services.agent import run_agent

logger = logging.getLogger("bi_agent")

router = APIRouter(prefix="/query", tags=["query"])


def save_history(user_id: int, question: str, response: QueryResponse):
    """History save karta hai. Fail ho toh main response par asar nahi padta."""
    db = SessionLocal()
    try:
        record = QueryHistory(
            user_id=user_id,
            natural_language_query=question,
            generated_sql=response.sql,
            result_summary=(response.answer or "")[:1000],
            status=response.status,
        )
        db.add(record)
        db.commit()
    except Exception:
        logger.exception("Could not save query history")
        db.rollback()
    finally:
        db.close()


def process_question(question: str) -> QueryResponse:
    try:
        state = run_agent(question)
    except Exception:
        logger.exception("Agent failed")
        return QueryResponse(
            answer="Something went wrong while answering. Please try again.",
            status="failed",
        )

    data = state.get("data")
    return QueryResponse(
        answer=state["answer"],
        sql=state.get("sql"),
        chart_data={"data": data} if data else None,
        status=state["status"],
    )


@router.post("/", response_model=QueryResponse)
def run_query(payload: QueryRequest, current_user: User = Depends(limit_query)):
    response = process_question(payload.question)
    save_history(current_user.id, payload.question, response)
    return response


@router.get("/history", response_model=List[QueryHistoryOut])
def get_history(current_user: User = Depends(get_current_user)):
    db = SessionLocal()
    try:
        rows = (
            db.query(QueryHistory)
            .filter(QueryHistory.user_id == current_user.id)
            .order_by(QueryHistory.id.desc())
            .limit(20)
            .all()
        )
        return rows
    finally:
        db.close()