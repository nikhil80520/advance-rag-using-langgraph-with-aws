from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from app.agents.state import AgentState
from app.agents.nodes.planner import planner_node
from app.agents.nodes.retriever import retrieve_node
from app.agents.nodes.responder import generate_node
from app.logger import logger

# ── Graph Definition ──────────────────────────────────────────────────────────

workflow = StateGraph(AgentState)

workflow.add_node("planner",   planner_node)
workflow.add_node("retriever", retrieve_node)
workflow.add_node("responder", generate_node)


def route_planner(state: AgentState):
    """Routes the workflow based on the planner's decision."""
    if state["current_query"] == "CONVERSATIONAL":
        return "responder"
    return "retriever"


workflow.set_entry_point("planner")

workflow.add_conditional_edges(
    "planner",
    route_planner,
    {"retriever": "retriever", "responder": "responder"},
)

workflow.add_edge("retriever", "responder")
workflow.add_edge("responder", END)


# ── Memory / Checkpointer ─────────────────────────────────────────────────────

def get_checkpointer():
    """
    Returns a PostgresSaver (persistent memory) or MemorySaver (local fallback).

    ─── Does PostgresSaver auto-create its tables? ───────────────────────────
    NO. You MUST call checkpointer.setup() once before the app starts serving
    requests. setup() runs the DDL that creates these 4 tables in your RDS DB:

        checkpoints           — full agent state snapshot per thread_id
        checkpoint_blobs      — large binary data embedded in state
        checkpoint_writes     — pending writes between graph steps
        checkpoint_migrations — tracks schema migration versions

    After the first run, setup() is idempotent — it uses IF NOT EXISTS
    internally, so calling it on every startup is safe and recommended.
    ─────────────────────────────────────────────────────────────────────────
    """
    from app.config import settings

    if settings.LOCAL_MODE:
        logger.info("Using in-memory MemorySaver (LOCAL_MODE=true)")
        return MemorySaver()

    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        from psycopg_pool import ConnectionPool

        conninfo = (
            f"postgresql://{settings.DB_USER}:{settings.DB_PASS}"
            f"@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
        )

        # Open a persistent connection pool — stays alive for the app lifetime
        pool = ConnectionPool(conninfo=conninfo, max_size=10, open=True)

        # Build the checkpointer from the pool
        checkpointer = PostgresSaver(pool)

        # ── MUST call setup() before first use ────────────────────────────
        # This creates the 4 LangGraph tables if they don't exist yet.
        # It is IDEMPOTENT — safe to call on every startup (uses IF NOT EXISTS).
        # Without this call, the first agent invocation will crash with:
        #   "relation 'checkpoints' does not exist"
        checkpointer.setup()
        # ──────────────────────────────────────────────────────────────────

        logger.info("PostgresSaver ready — LangGraph memory backed by RDS PostgreSQL")
        return checkpointer

    except Exception as e:
        logger.warning("Postgres checkpointer failed (%s) — falling back to MemorySaver", e)
        return MemorySaver()


# ── Compile ───────────────────────────────────────────────────────────────────

checkpointer = get_checkpointer()
rag_agent    = workflow.compile(checkpointer=checkpointer)
