from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional
import sys
from pathlib import Path

# Ensure project root is on sys.path so sibling packages (like `agent`) can be imported
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.graph_agent import create_agent
from neo4j import GraphDatabase
import os
from dotenv import load_dotenv

load_dotenv()

# Application version
__version__ = "1.0.1"

app = FastAPI(
    title="Agentic AI with GraphRAG",
    description="Multi-agent system with Neo4j knowledge graph and GraphRAG pipeline",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = None
neo4j_driver = None

class QueryRequest(BaseModel):
    query: str
    max_steps: Optional[int] = 10

class QueryResponse(BaseModel):
    query: str
    answer: str
    steps: int
    tool_calls: list
    workflow_trace: list

@app.on_event("startup")
async def startup_event():
    global agent, neo4j_driver
    agent = create_agent()
    
    neo4j_driver = GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        auth=(
            os.getenv("NEO4J_USER", "neo4j"),
            os.getenv("NEO4J_PASSWORD")
        )
    )
    print("✓ Application started successfully")

@app.on_event("shutdown")
async def shutdown_event():
    if agent:
        agent.close()
    if neo4j_driver:
        neo4j_driver.close()
    print("✓ Application shut down successfully")

@app.get("/")
async def root():
    return {
        "message": "Agentic AI with GraphRAG API",
        "version": "1.0.0",
        "endpoints": {
            "/ask": "POST - Ask a question to the agent",
            "/graph-info": "GET - Get knowledge graph metadata",
            "/health": "GET - Health check"
        }
    }

@app.post("/ask", response_model=QueryResponse)
async def ask_question(request: QueryRequest):
    try:
        result = agent.run(request.query)
        return QueryResponse(**result)
    except Exception as e:
        import traceback
        error_detail = f"Error processing query: {str(e)}\n{traceback.format_exc()}"
        print(error_detail)
        raise HTTPException(status_code=500, detail=error_detail)

@app.get("/graph-info")
async def get_graph_info():
    try:
        with neo4j_driver.session() as session:
            movie_count = session.run("MATCH (m:Movie) RETURN count(m) as count").single()['count']
            person_count = session.run("MATCH (p:Person) RETURN count(p) as count").single()['count']
            genre_count = session.run("MATCH (g:Genre) RETURN count(g) as count").single()['count']
            relationship_count = session.run("MATCH ()-[r]->() RETURN count(r) as count").single()['count']
            
            genres = session.run("MATCH (g:Genre) RETURN g.name as name ORDER BY g.name").data()
            
            sample_movies = session.run("""
                MATCH (m:Movie)
                RETURN m.title as title, m.year as year, m.rating as rating
                ORDER BY m.rating DESC
                LIMIT 5
            """).data()
            
            return {
                "statistics": {
                    "movies": movie_count,
                    "people": person_count,
                    "genres": genre_count,
                    "relationships": relationship_count
                },
                "genres": [g['name'] for g in genres],
                "top_movies": sample_movies
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching graph info: {str(e)}")

@app.get("/health")
async def health_check():
    neo4j_status = "unknown"
    agent_status = "unknown"
    
    try:
        neo4j_driver.verify_connectivity()
        neo4j_status = "connected"
    except:
        neo4j_status = "disconnected"
    
    agent_status = "ready" if agent else "not initialized"
    
    return {
        "status": "healthy" if neo4j_status == "connected" and agent_status == "ready" else "degraded",
        "neo4j": neo4j_status,
        "agent": agent_status
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        reload=True
    )
