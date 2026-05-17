# 💾 Step 2: Persistent Agentic Memory (PostgreSQL)

This phase upgrades the "Brain" of our RAG agent. Instead of losing its memory every time the server restarts, the agent will now store all conversation checkpoints in an **RDS PostgreSQL** database.

## 🛠️ Changes Breakdown

### 1. Hybrid Environment Logic (`LOCAL_MODE`)
We are adding a `LOCAL_MODE` flag to our configuration.
*   **LOCAL_MODE = True**: The agent uses the standard `MemorySaver()` (RAM). No database connection is attempted. Perfect for quick local testing.
*   **LOCAL_MODE = False (Default)**: The agent attempts to connect to AWS RDS PostgreSQL and initializes `PostgresSaver()`.

### 2. Database Service (`app/services/aws/database_service.py`)
This new service acts as the bridge. It manages connections to our RDS PostgreSQL database with proper connection pooling using `psycopg_pool`.

### 3. Graph Logic Upgrade (`app/agents/graph.py`)
We are modifying the graph compilation.
*   We've added a `get_checkpointer()` function.
*   This function dynamically returns either the Postgres or the Memory checkpointer based on the `LOCAL_MODE` setting.

## 🛡️ Security Benefits
By using connection pooling with proper security group configuration, we ensure that our database credentials are managed through AWS Secrets Manager and IAM roles. All communication is encrypted in transit.
