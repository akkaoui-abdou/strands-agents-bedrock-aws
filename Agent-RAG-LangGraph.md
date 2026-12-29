Oui. Pour construire un **Agentic RAG professionnel** avec **Python + FastAPI + LangGraph + PostgreSQL/pgvector**, je te conseille de séparer clairement **API**, **orchestration agentique**, **retrieval**, **LLM** et **persistence**.

FastAPI sert d'interface HTTP, LangGraph orchestre le workflow de l'agent, et PostgreSQL + pgvector sert de base de connaissances vectorielle. pgvector supporte notamment la recherche par similarité cosinus et les index HNSW/IVFFlat. ([FastAPI][1])

## 1. Architecture cible

```text
                         ┌──────────────────┐
                         │     Client       │
                         │ Web / Frontend   │
                         └────────┬─────────┘
                                  │
                              HTTP / JSON
                                  │
                                  ▼
                    ┌──────────────────────────┐
                    │         FastAPI          │
                    │                          │
                    │ POST /api/v1/chat        │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │       LangGraph          │
                    │                          │
                    │      AI Agent            │
                    │                          │
                    │ ┌──────────────────────┐ │
                    │ │ Decide / Reason      │ │
                    │ └──────────┬───────────┘ │
                    │            │              │
                    │       Need knowledge?    │
                    │        /          \       │
                    │      YES           NO     │
                    │       │             │     │
                    │       ▼             │     │
                    │    Retriever         │     │
                    │       │             │     │
                    │       ▼             ▼     │
                    │    Context        Action  │
                    │       │             │     │
                    │       └──────┬──────┘     │
                    │              ▼            │
                    │            LLM             │
                    └──────────────┬────────────┘
                                   │
                         ┌─────────┴─────────┐
                         ▼                   ▼
                PostgreSQL/pgvector       Tools
                         │              APIs / DB
                         ▼
                    Documents
                    Embeddings
                    Metadata
```

L'idée importante est :

> **Le RAG devient un outil que l'agent peut décider d'utiliser.**

Ce n'est donc plus simplement :

```text
Question → RAG → LLM → réponse
```

mais :

```text
Question
   ↓
Agent
   ↓
Décision
   ├── répondre directement
   ├── utiliser RAG
   ├── utiliser une API
   ├── utiliser SQL
   └── combiner plusieurs outils
```

---

# 2. Stack technique

Je partirais sur :

```text
Python 3.12+
│
├── FastAPI
├── Pydantic
├── LangGraph
├── LangChain
│
├── LLM
│   └── OpenAI / Anthropic / AWS Bedrock
│
├── Embeddings
│   └── OpenAI / Bedrock / HuggingFace
│
├── PostgreSQL
│   └── pgvector
│
├── SQLAlchemy
│
└── Docker
```

FastAPI fournit notamment le routage, la validation Pydantic et la documentation OpenAPI automatique. ([FastAPI][1])

---

# 3. Structure du projet

Pour un projet sérieux, je ne mettrais pas tout dans `main.py`.

```text
agentic-rag/
│
├── app/
│   │
│   ├── main.py
│   │
│   ├── api/
│   │   └── routes/
│   │       ├── chat.py
│   │       └── documents.py
│   │
│   ├── agent/
│   │   ├── graph.py
│   │   ├── state.py
│   │   ├── nodes.py
│   │   └── tools.py
│   │
│   ├── rag/
│   │   ├── loader.py
│   │   ├── chunker.py
│   │   ├── embeddings.py
│   │   ├── retriever.py
│   │   └── reranker.py
│   │
│   ├── llm/
│   │   └── provider.py
│   │
│   ├── db/
│   │   ├── database.py
│   │   ├── models.py
│   │   └── repositories.py
│   │
│   ├── schemas/
│   │   ├── chat.py
│   │   └── documents.py
│   │
│   └── core/
│       └── config.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── docker/
│   └── postgres/
│
├── docker-compose.yml
├── requirements.txt
└── .env
```

Cette séparation est intéressante à présenter en entretien car elle permet de respecter une approche **Clean Architecture / séparation des responsabilités**.

---

# 4. PostgreSQL + pgvector

On commence par PostgreSQL.

```yaml
services:

  postgres:
    image: pgvector/pgvector:pg18
    container_name: agentic_rag_postgres
    environment:
      POSTGRES_DB: agentic_rag
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

Puis :

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

pgvector ajoute à PostgreSQL un type `vector` et permet notamment des recherches par distance L2, inner product et cosine distance. ([GitHub][2])

---

# 5. Modèle de données

On peut commencer avec une table :

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    source TEXT,
    metadata JSONB,
    embedding VECTOR(1536),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

`1536` dépend du modèle d'embedding choisi.

Il faut donc adapter cette dimension au modèle utilisé.

---

# 6. Index vectoriel

Pour une première version :

```sql
CREATE INDEX documents_embedding_idx
ON documents
USING hnsw (embedding vector_cosine_ops);
```

pgvector recommande HNSW lorsqu'on recherche un bon compromis vitesse/rappel ; IVFFlat est également disponible et possède d'autres compromis en matière de construction, mémoire et recherche. ([GitHub][2])

---

# 7. Pipeline d'ingestion

Avant de parler de l'agent, il faut construire le **pipeline d'ingestion**.

```text
PDF / DOCX / HTML / Markdown
          │
          ▼
     Document Loader
          │
          ▼
        Cleaning
          │
          ▼
       Chunking
          │
          ▼
      Embeddings
          │
          ▼
     PostgreSQL
       pgvector
```

Par exemple :

```text
Document
   ↓
100 pages
   ↓
500 chunks
   ↓
500 embeddings
   ↓
PostgreSQL
```

---

# 8. Chunking

Supposons un document :

```text
Procédure de déploiement Kubernetes

1. Préparer le cluster
2. Configurer les secrets
3. Déployer l'application
4. Vérifier les pods
5. Vérifier les logs
...
```

On ne veut généralement pas envoyer tout le document au LLM.

On le découpe :

```text
Chunk 1
"Préparer le cluster..."

Chunk 2
"Configurer les secrets..."

Chunk 3
"Déployer l'application..."

Chunk 4
"Vérifier les pods..."
```

Avec éventuellement un overlap :

```text
chunk_size = 800 tokens
chunk_overlap = 100 tokens
```

Le choix réel dépend fortement de la structure des documents et doit être évalué.

---

# 9. Embedding

On transforme :

```text
"Comment redémarrer un pod Kubernetes ?"
```

en vecteur :

```text
[0.021, -0.18, 0.74, ...]
```

Puis on stocke ce vecteur dans PostgreSQL.

---

# 10. Retrieval

Supposons que l'utilisateur demande :

> Comment redémarrer un pod Kubernetes ?

On transforme la question en embedding :

```text
query
 ↓
embedding
 ↓
PostgreSQL
 ↓
similarity search
```

SQL simplifié :

```sql
SELECT
    id,
    content,
    metadata,
    embedding <=> :query_embedding AS distance
FROM documents
ORDER BY embedding <=> :query_embedding
LIMIT 5;
```

Avec pgvector, `<=>` correspond à la distance cosinus. ([GitHub][2])

---

# 11. Mais voici où commence l'Agentic RAG

Un RAG classique ferait :

```text
Question
 ↓
Search
 ↓
Top 5 documents
 ↓
LLM
```

Avec LangGraph :

```text
                  ┌─────────────┐
                  │    START    │
                  └──────┬──────┘
                         ↓
                  ┌─────────────┐
                  │   Analyze   │
                  │   request   │
                  └──────┬──────┘
                         ↓
                 Need retrieval?
                    /         \
                  YES          NO
                   ↓            ↓
              Retrieve       Answer
                   ↓
               Evaluate
                   ↓
             Enough context?
                /       \
              NO         YES
              ↓           ↓
        Rewrite query    Answer
              │
              └──────→ Retrieve
```

C'est exactement le genre de workflow pour lequel **LangGraph** devient intéressant.

---

# 12. Définir l'état du graphe

Par exemple :

```python
from typing import TypedDict


class AgentState(TypedDict):
    question: str
    documents: list
    answer: str
    needs_retrieval: bool
    attempts: int
```

L'état circule entre les différents nœuds.

---

# 13. Node `retrieve`

```python
def retrieve(state: AgentState):

    question = state["question"]

    documents = retriever.search(
        query=question,
        top_k=5
    )

    return {
        "documents": documents,
        "attempts": state["attempts"] + 1
    }
```

---

# 14. Node `generate`

```python
def generate(state: AgentState):

    context = "\n\n".join(
        document["content"]
        for document in state["documents"]
    )

    prompt = f"""
    Réponds à la question en utilisant uniquement
    les informations du contexte.

    CONTEXTE:
    {context}

    QUESTION:
    {state["question"]}
    """

    response = llm.invoke(prompt)

    return {
        "answer": response.content
    }
```

---

# 15. Le vrai intérêt : décider s'il faut chercher

On peut ajouter un nœud :

```python
def analyze_question(state):

    question = state["question"]

    # décision réalisée par le LLM
    decision = llm.invoke(
        f"""
        Détermine si cette question nécessite
        de consulter la base documentaire.

        Question:
        {question}

        Réponds uniquement:
        RETRIEVE
        ou
        DIRECT
        """
    )

    return {
        "needs_retrieval":
            "RETRIEVE" in decision.content
    }
```

---

# 16. Construire le graphe

Conceptuellement :

```python
from langgraph.graph import StateGraph, END

graph = StateGraph(AgentState)

graph.add_node("analyze", analyze_question)
graph.add_node("retrieve", retrieve)
graph.add_node("generate", generate)

graph.set_entry_point("analyze")

graph.add_conditional_edges(
    "analyze",
    route_question,
    {
        "retrieve": "retrieve",
        "direct": "generate"
    }
)

graph.add_edge("retrieve", "generate")
graph.add_edge("generate", END)

agent = graph.compile()
```

On obtient :

```text
                 START
                   │
                   ▼
                Analyze
                /     \
               /       \
         retrieve      direct
             │            │
             ▼            │
          Retrieve        │
             │            │
             └──────┬─────┘
                    ▼
                 Generate
                    │
                    ▼
                   END
```

---

# 17. FastAPI devant l'agent

On expose ensuite l'agent :

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class ChatRequest(BaseModel):
    question: str


@app.post("/api/v1/chat")
async def chat(request: ChatRequest):

    result = agent.invoke({
        "question": request.question,
        "documents": [],
        "answer": "",
        "needs_retrieval": False,
        "attempts": 0
    })

    return {
        "answer": result["answer"]
    }
```

FastAPI peut ensuite générer automatiquement la documentation OpenAPI de l'API. ([FastAPI][1])

---

# 18. On peut aller beaucoup plus loin

Un véritable **Agentic RAG production-ready** devrait plutôt ressembler à ceci :

```text
                         USER
                           │
                           ▼
                    ┌──────────────┐
                    │    FastAPI   │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │  LangGraph   │
                    │              │
                    │    Agent     │
                    └──────┬───────┘
                           │
             ┌─────────────┼─────────────┐
             │             │             │
             ▼             ▼             ▼
          RAG Tool      SQL Tool      API Tool
             │             │             │
             ▼             ▼             ▼
        PostgreSQL      PostgreSQL    External API
        + pgvector
             │
             ▼
        Documents
```

---

# 19. Ajouter un Reranker

C'est une amélioration importante.

Au lieu de :

```text
Query
 ↓
Vector Search
 ↓
Top 5
 ↓
LLM
```

on peut faire :

```text
Query
 ↓
Vector Search
 ↓
Top 20
 ↓
Reranker
 ↓
Top 5
 ↓
LLM
```

Pourquoi ?

La recherche vectorielle trouve des documents **sémantiquement proches**, mais les premiers résultats ne sont pas nécessairement les plus pertinents pour la question précise.

---

# 20. Ajouter Hybrid Search

Avec PostgreSQL, tu peux combiner :

```text
Semantic Search
       +
Keyword Search
       ↓
   Fusion
       ↓
   Reranking
```

Par exemple :

```text
Question:

"Comment configurer timeout Gunicorn ?"
```

La recherche vectorielle comprend :

> configuration serveur / timeout / Gunicorn

La recherche full-text peut identifier précisément :

> `gunicorn`, `timeout`

pgvector documente justement l'utilisation conjointe de la recherche vectorielle et du full-text search PostgreSQL pour réaliser une recherche hybride. ([GitHub][2])

---

# 21. Ajouter une boucle de correction

C'est là qu'on commence vraiment à avoir un **Agentic RAG**.

```text
                 Question
                    │
                    ▼
                Retrieve
                    │
                    ▼
              Evaluate Context
                    │
             ┌──────┴──────┐
             │             │
          Good           Bad
             │             │
             ▼             ▼
          Generate     Rewrite Query
                           │
                           ▼
                        Retrieve
```

Exemple :

Utilisateur :

> Pourquoi le serveur SRV-123 est-il DOWN ?

Première recherche :

```text
"serveur DOWN"
```

Résultats insuffisants.

L'agent peut reformuler :

```text
"SRV-123 status monitoring incident"
```

Puis refaire une recherche.

---

# 22. Ajouter des Tools

Supposons maintenant que ton agent soit un **agent de support IT**.

Il peut disposer de :

```python
tools = [
    search_knowledge_base,
    get_server_status,
    get_server_logs,
    create_incident,
    restart_service
]
```

L'agent peut décider :

```text
Utilisateur :
"Pourquoi SRV-123 est DOWN ?"

             ↓

          Agent
             │
       ┌─────┴──────┐
       ▼            ▼
      RAG        Server API
       │            │
       ▼            ▼
  procédure      status=DOWN
       │            │
       └──────┬─────┘
              ▼
           Reasoning
              │
              ▼
           Response
```

Et éventuellement :

```text
create_incident()
```

---

# 23. Attention : lecture ≠ action

Dans un agent professionnel, je séparerais les tools :

### Read tools

```text
search_documents()
get_server_status()
get_logs()
query_database()
```

### Write/action tools

```text
restart_server()
create_ticket()
send_email()
update_database()
```

Les actions destructives devraient avoir des **permissions et éventuellement une validation humaine**.

Par exemple :

```text
Agent
  │
  ▼
restart_server()
  │
  ▼
Human approval
  │
  ├── APPROVE → execute
  │
  └── REJECT  → stop
```

C'est particulièrement important dans un environnement d'entreprise.

---

# 24. Persistence / mémoire

Tu peux également utiliser PostgreSQL pour conserver :

```text
conversations
messages
agent states
tool calls
documents
embeddings
```

Par exemple :

```text
PostgreSQL

├── documents
├── document_chunks
├── conversations
├── messages
├── agent_runs
└── tool_calls
```

Cela permet de distinguer :

**RAG**

> connaissance externe

**Memory**

> historique/context utilisateur

Ce sont deux concepts différents.

---

# 25. Architecture finale que je te recommande

Pour ton profil **Senior Python / FastAPI / DevOps / AI Agent**, je présenterais cette architecture :

```text
                         ┌─────────────────────┐
                         │       Client        │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │       FastAPI       │
                         │                     │
                         │ Auth / Validation   │
                         │ REST / Streaming    │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │      LangGraph      │
                         │                     │
                         │ Agent Orchestrator  │
                         └──────────┬──────────┘
                                    │
              ┌─────────────────────┼────────────────────┐
              │                     │                    │
              ▼                     ▼                    ▼
       ┌────────────┐       ┌─────────────┐      ┌────────────┐
       │ RAG Tool   │       │  SQL Tool   │      │  API Tool  │
       └─────┬──────┘       └──────┬──────┘      └─────┬──────┘
             │                     │                    │
             ▼                     ▼                    ▼
       ┌─────────────────────────────────────────────────────┐
       │                   PostgreSQL                        │
       │                                                     │
       │  pgvector      relational data      conversations   │
       └─────────────────────────────────────────────────────┘
             │
             ▼
       ┌───────────────┐
       │  Embeddings   │
       └───────────────┘

                       + LLM
                         │
              OpenAI / Anthropic / Bedrock
```

## 26. Les 5 niveaux à retenir

Pour un entretien, retiens surtout cette progression :

```text
Niveau 1
RAG
Question → Retrieval → LLM

Niveau 2
Agentic RAG
Question → Agent → Retrieval → LLM

Niveau 3
Tool-using Agent
Agent → RAG + API + SQL + autres tools

Niveau 4
Adaptive Agentic RAG
Agent → Retrieve → Evaluate → Rewrite → Retrieve

Niveau 5
Production Agent
Agent
 + RAG
 + Tools
 + Memory
 + Guardrails
 + Human-in-the-loop
 + Observability
 + Evaluation
```

Et **PostgreSQL + pgvector** est particulièrement intéressant ici parce que tu peux conserver dans le même écosystème les **données relationnelles, les métadonnées, les conversations et les embeddings**, tout en bénéficiant des recherches vectorielles et des index HNSW/IVFFlat. ([GitHub][2])

Pour un projet portfolio/interview, je construirais ensuite un **mini-projet complet “AI IT Support Agent”** : upload de PDF → chunking → embeddings → pgvector → **LangGraph avec `retrieve → grade → rewrite → generate`** → outils `get_server_status`/`create_ticket` → API FastAPI → Docker → tests pytest. C'est beaucoup plus démonstratif qu'un simple chatbot RAG.

[1]: https://fastapi.tiangolo.com/fr/tutorial/first-steps/?utm_source=chatgpt.com "Démarrer - FastAPI"
[2]: https://github.com/pgvector/pgvector?utm_source=chatgpt.com "GitHub - pgvector/pgvector: Open-source vector similarity search for Postgres · GitHub"
