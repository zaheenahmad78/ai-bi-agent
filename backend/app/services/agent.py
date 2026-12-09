"""LangGraph agent:

retrieve_schema -> generate_sql -> validate -> execute -> insight
                        ^             |          |
                        +--- retry ---+----------+   (MAX_SQL_ATTEMPTS tak)
"""
from typing import Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from app.core.config import settings
from app.services import ai_service
from app.services.schema_catalog import render_schema, retrieve_tables
from app.services.sql_validator import InvalidSQLError, UnsafeSQLError, validate_sql

BLOCKED_MESSAGE = "This request was blocked for safety. Only read-only questions about your business data are allowed."
FAILED_MESSAGE = "I could not build a working query for this question. Please try rephrasing it."


class AgentState(TypedDict, total=False):
    question: str
    available: list
    tables: list
    sql: Optional[str]
    error: Optional[str]
    attempts: int
    data: list
    status: str
    answer: str


def retrieve_schema(state: AgentState) -> dict:
    available = sorted(ai_service.available_tables())
    tables = (
        retrieve_tables(state["question"], set(available))
        if settings.SCHEMA_RETRIEVAL else available
    )
    return {"available": available, "tables": tables, "attempts": 0}


def generate(state: AgentState) -> dict:
    # Retry par poora schema: ho sakta hai retrieval se koi table chhoot gaya ho
    tables = state["available"] if state.get("error") else state["tables"]
    sql = ai_service.generate_sql(
        state["question"], render_schema(tables), state.get("sql"), state.get("error")
    )
    return {"sql": sql, "attempts": state["attempts"] + 1, "error": None}


def validate(state: AgentState) -> dict:
    try:
        safe_sql = validate_sql(state["sql"], state["available"], settings.MAX_ROWS)
    except UnsafeSQLError as e:
        return {"status": "blocked", "answer": f"This request was blocked for safety. {e}"}
    except InvalidSQLError as e:
        return {"error": str(e)}
    return {"sql": safe_sql}


def execute(state: AgentState) -> dict:
    try:
        data = ai_service.execute_sql(state["sql"])
    except Exception as e:
        ai_service.logger.warning("SQL execution failed: %s", e)
        # Retry ke liye sirf database ka error message, connection details nahi
        orig = getattr(e, "orig", None)
        message = getattr(getattr(orig, "diag", None), "message_primary", None)
        return {"error": message or "The query could not be executed."}

    if len(data) == 1 and str(next(iter(data[0].values()))).lower() == "blocked":
        return {"status": "blocked", "answer": BLOCKED_MESSAGE}
    return {"data": data}


def insight(state: AgentState) -> dict:
    data = state["data"]
    if not data:
        return {"status": "success", "answer": "No data found for your question."}
    text = ai_service.generate_insight(state["question"], data)
    return {"status": "success", "answer": text or f"Here is the data I found: {data[:3]}"}


def give_up(state: AgentState) -> dict:
    return {"status": "failed", "answer": FAILED_MESSAGE}


def _route(next_node: str):
    def router(state: AgentState) -> str:
        if state.get("status") == "blocked":
            return END
        if state.get("error"):
            return "generate_sql" if state["attempts"] < settings.MAX_SQL_ATTEMPTS else "give_up"
        return next_node
    return router


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("retrieve_schema", retrieve_schema)
    graph.add_node("generate_sql", generate)
    graph.add_node("validate", validate)
    graph.add_node("execute", execute)
    graph.add_node("insight", insight)
    graph.add_node("give_up", give_up)

    graph.add_edge(START, "retrieve_schema")
    graph.add_edge("retrieve_schema", "generate_sql")
    graph.add_edge("generate_sql", "validate")
    graph.add_conditional_edges("validate", _route("execute"), ["execute", "generate_sql", "give_up", END])
    graph.add_conditional_edges("execute", _route("insight"), ["insight", "generate_sql", "give_up", END])
    graph.add_edge("insight", END)
    graph.add_edge("give_up", END)
    return graph.compile()


agent = build_graph()


def run_agent(question: str) -> AgentState:
    return agent.invoke({"question": question}, {"recursion_limit": 8 + 3 * settings.MAX_SQL_ATTEMPTS})
