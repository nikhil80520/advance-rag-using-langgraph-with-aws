from app.logger import logger
from langchain_aws import ChatBedrock
from app.agents.state import AgentState
from app.config import settings

llm = ChatBedrock(
    model_id=settings.BEDROCK_LLM_MODEL,
    region_name=settings.AWS_REGION,
    model_kwargs={"temperature": 0.1, "max_tokens": 8192},
)


def generate_node(state: AgentState):
    """
    Synthesizes a response using both Documentation Context AND Conversation History.
    Powered by Amazon Bedrock Qwen3 32B.
    """
    query = state["current_query"]

    history_str = ""
    for msg in state["messages"][:-1]:
        role = "User" if msg["role"] == "user" else "Assistant"
        history_str += f"{role}: {msg['content']}\n"

    user_msg = state["messages"][-1]["content"] if state["messages"] else ""

    if query == "CONVERSATIONAL":
        logger.info("Generating conversational response using memory")
        prompt = f"""
        You are a friendly and helpful Enterprise AI Assistant.
        Answer the user's latest message using the CONVERSATION HISTORY below.

        CONVERSATION HISTORY:
        {history_str}

        LATEST MESSAGE:
        "{user_msg}"
        """
    else:
        logger.info("Generating technical RAG response")
        max_context_chars = 60000
        full_context = ""

        for doc in state["documents"]:
            if len(full_context) + len(doc) < max_context_chars:
                full_context += doc + "\n\n"
            else:
                logger.warning("Context truncated at 60K chars")
                break

        prompt = f"""
        You are a Senior Technical Architect.
        Answer the question using the TECHNICAL CONTEXT provided.

        TECHNICAL CONTEXT:
        {full_context}

        CONVERSATION HISTORY:
        {history_str}

        USER QUESTION:
        "{user_msg}"
        """

    try:
        response = llm.invoke(prompt)
        logger.info("Response synthesized successfully")
        return {
            "final_answer": response.content,
            "status": "Response generated.",
            "messages": [{"role": "assistant", "content": response.content}],
        }
    except Exception as e:
        logger.error("LLM generation failed: %s", e)
        raise
