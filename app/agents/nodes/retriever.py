from app.logger import logger
from app.agents.state import AgentState
from app.services.retrieval.pgvector_service import search_enterprise_knowledge
from app.services.retrieval.ranking_service import rerank_documents


def retrieve_node(state: AgentState):
    """
    Performs vector search via pgvector (PostgreSQL) and semantic reranking.
    """
    query = state["current_query"]

    logger.info("Searching pgvector for: %s", query)
    raw_results = search_enterprise_knowledge(query, limit=15)
    logger.info("Retrieved %d candidates from pgvector", len(raw_results))

    doc_contents = [doc["content"] for doc in raw_results]
    reranked_contents = rerank_documents(query, doc_contents, top_n=5)
    logger.info("Reranking complete — kept top 5 most relevant chunks")

    formatted_docs = [f"CONTENT: {doc}" for doc in reranked_contents]

    return {
        "documents": formatted_docs,
        "status": "Found technical context.",
        "plan": state["plan"] + ["Context Retrieved"],
    }
