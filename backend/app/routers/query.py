from typing import List
from fastapi import APIRouter, Depends
from app.database import SessionLocal
from app.schemas import QueryRequest, QueryResponse, QueryHistoryOut
from app.models import User, QueryHistory
from app.core.security import get_current_user
from app.services.ai_service import (
    generate_sql_from_question,
    execute_sql_and_get_answer,
    validate_sql,
    generate_insight,
)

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
        db.rollback()
    finally:
        db.close()


def process_question(question: str) -> QueryResponse:
    generated_sql = None
    try:
        # 1. Question se SQL banao
        generated_sql = generate_sql_from_question(question)

        # 2. SQL validate karo
        try:
            safe_sql = validate_sql(generated_sql)
        except ValueError as ve:
            return QueryResponse(
                answer=f"This request was blocked for safety. {ve}",
                sql=generated_sql,
                status="blocked"
            )

        # 3. SQL execute karo
        data = execute_sql_and_get_answer(safe_sql)

        if isinstance(data, dict) and "error" in data:
            return QueryResponse(
                answer=f"Query execution failed: {data['error']}",
                sql=safe_sql,
                status="failed"
            )

        # 4. "blocked" marker check
        if (
            data
            and len(data) == 1
            and str(list(data[0].values())[0]).lower() == "blocked"
        ):
            return QueryResponse(
                answer="This request was blocked for safety. Only read-only questions about your business data are allowed.",
                sql=safe_sql,
                status="blocked"
            )

        if not data:
            return QueryResponse(
                answer="No data found for your question.",
                sql=safe_sql,
                status="success"
            )

        # 5. AI insight
        insight = generate_insight(question, data)
        answer = insight or f"Here is the data I found: {data[:3]}"

        return QueryResponse(
            answer=answer,
            sql=safe_sql,
            chart_data={"data": data},
            status="success"
        )

    except Exception as e:
        return QueryResponse(
            answer=f"An error occurred: {str(e)}",
            sql=generated_sql,
            status="failed"
        )


@router.post("/", response_model=QueryResponse)
def run_query(payload: QueryRequest, current_user: User = Depends(get_current_user)):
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