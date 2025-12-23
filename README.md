# Agentic AI System with GraphRAG

A multi-agent AI system that combines LangGraph, Neo4j knowledge graphs, and GraphRAG for intelligent reasoning over structured data.

## Project Structure

```
agentic-ai-graphrag/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration settings
│   └── requirements.txt        # Python dependencies
├── agent/
│   ├── graph_agent.py          # LangGraph agent workflow
│   ├── tools.py                # Custom tools implementation
│   └── graphrag.py             # GraphRAG pipeline
├── neo4j/
│   ├── setup_graph.py          # Graph initialization script
│   ├── schema.cypher           # Cypher schema definitions
│   └── sample_data.cypher      # Sample data population
├── frontend/
│   └── index.html              # Simple web UI
├── tests/
│   └── test_scenarios.py       # Test scenarios
├── .env.example                # Environment variables template
├── requirements.txt            # Root dependencies
└── README.md                   # This file
```

## Features

- Multi-step agent workflow using LangGraph
- Neo4j knowledge graph with movie domain
- GraphRAG pipeline with vector + graph retrieval
- Custom tools (web search, graph query)
- FastAPI REST endpoints
- Simple web chat interface
- Agent-to-agent communication capability

## Quick Start

### 1. Clone and Setup

```bash
git clone <your-repo>
cd agentic-ai-graphrag
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment Configuration

```bash
cp .env.example .env
```

Edit `.env` with your credentials:
```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
OPENAI_API_KEY=your_openai_key
PINECONE_API_KEY=your_pinecone_key
```

### 3. Start Neo4j

**Option A: Docker**
```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your_password \
  neo4j:latest
```

**Option B: Neo4j Desktop**
- Download from neo4j.com
- Create a new database
- Start the database

### 4. Initialize Knowledge Graph

```bash
python neo4j/setup_graph.py
```

### 5. Start Backend API

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API will be available at: http://localhost:8000

### 6. Open Frontend

Open `frontend/index.html` in your browser or serve it:
```bash
python -m http.server 8080
```

Then visit: http://localhost:8080/frontend/

## API Endpoints

### POST /ask
Send a query to the agent
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What movies did Tom Hanks act in?"}'
```

### GET /graph-info
Get knowledge graph metadata
```bash
curl http://localhost:8000/graph-info
```

### GET /health
Health check endpoint
```bash
curl http://localhost:8000/health
```

## Running Tests

```bash
python tests/test_scenarios.py
```

## Architecture

The system uses a multi-layered architecture:

1. **Agent Layer**: LangGraph orchestrates multi-step reasoning
2. **Tool Layer**: Custom tools for search and graph queries
3. **GraphRAG Layer**: Combines vector similarity with graph traversal
4. **Storage Layer**: Neo4j for graph data, Pinecone for vectors
5. **API Layer**: FastAPI exposes REST endpoints

See `docs/architecture.md` for detailed documentation.

## Technologies Used

- **LangGraph**: Agent orchestration
- **Neo4j**: Graph database
- **OpenAI GPT-4**: Language model
- **FastAPI**: Backend framework
- **Pinecone**: Vector database
- **LangChain**: Tool integration

## License

MIT
