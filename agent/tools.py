from langchain.tools import BaseTool
from typing import Optional, Type, Any
from pydantic import BaseModel, Field, PrivateAttr
from neo4j import GraphDatabase
import os
import httpx

class GraphQueryInput(BaseModel):
    query: str = Field(description="Cypher query to execute against Neo4j")

class GraphQueryTool(BaseTool):
    name: str = "graph_query"
    description: str = "Execute Cypher queries against the Neo4j knowledge graph. Use this to find specific information about movies, actors, directors, and their relationships."
    args_schema: Type[BaseModel] = GraphQueryInput
    _driver: Any = PrivateAttr()
    
    def __init__(self):
        super().__init__()
        object.__setattr__(
            self,
            "_driver",
            GraphDatabase.driver(
                os.getenv("NEO4J_URI", "bolt://localhost:7687"),
                auth=(
                    os.getenv("NEO4J_USER", "neo4j"),
                    os.getenv("NEO4J_PASSWORD")
                )
            ),
        )
    
    def _run(self, query: str) -> str:
        try:
            with self._driver.session() as session:
                result = session.run(query)
                records = [dict(record) for record in result]
                
                if not records:
                    return "No results found"
                
                return str(records[:10])
        except Exception as e:
            return f"Error executing query: {str(e)}"
    
    async def _arun(self, query: str) -> str:
        return self._run(query)

class WebSearchInput(BaseModel):
    query: str = Field(description="Search query to look up on the web")

class WebSearchTool(BaseTool):
    name: str = "web_search"
    description: str = "Search the web for current information. Use this when you need information not available in the knowledge graph or need recent/current data."
    args_schema: Type[BaseModel] = WebSearchInput
    
    def _run(self, query: str) -> str:
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            return "Web search unavailable: API key not configured"
        
        try:
            url = "https://api.tavily.com/search"
            payload = {
                "api_key": api_key,
                "query": query,
                "search_depth": "basic",
                "max_results": 3
            }
            
            response = httpx.post(url, json=payload, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            
            results = []
            for item in data.get("results", [])[:3]:
                results.append(f"Title: {item.get('title')}\nContent: {item.get('content')}\n")
            
            return "\n".join(results) if results else "No results found"
        except Exception as e:
            return f"Error performing web search: {str(e)}"
    
    async def _arun(self, query: str) -> str:
        return self._run(query)

class MovieRecommendationInput(BaseModel):
    genre: str = Field(description="Genre of movies to recommend")
    min_rating: float = Field(description="Minimum rating threshold (0-10)")

class MovieRecommendationTool(BaseTool):
    name: str = "movie_recommendation"
    description: str = "Get movie recommendations based on genre and rating. Returns a list of movies matching the criteria."
    args_schema: Type[BaseModel] = MovieRecommendationInput
    
    def __init__(self):
        super().__init__()
        object.__setattr__(
            self,
            "_driver",
            GraphDatabase.driver(
                os.getenv("NEO4J_URI", "bolt://localhost:7687"),
                auth=(
                    os.getenv("NEO4J_USER", "neo4j"),
                    os.getenv("NEO4J_PASSWORD")
                )
            ),
        )
    
    def _run(self, genre: str, min_rating: float) -> str:
        try:
            query = """
            MATCH (m:Movie)-[:HAS_GENRE]->(g:Genre)
            WHERE g.name = $genre AND m.rating >= $min_rating
            RETURN m.title as title, m.year as year, m.rating as rating, m.plot as plot
            ORDER BY m.rating DESC
            LIMIT 5
            """
            
            with self._driver.session() as session:
                result = session.run(query, genre=genre, min_rating=min_rating)
                records = [dict(record) for record in result]
                
                if not records:
                    return f"No {genre} movies found with rating >= {min_rating}"
                
                recommendations = []
                for rec in records:
                    recommendations.append(
                        f"{rec['title']} ({rec['year']}) - Rating: {rec['rating']}\n{rec['plot']}"
                    )
                
                return "\n\n".join(recommendations)
        except Exception as e:
            return f"Error getting recommendations: {str(e)}"
    
    async def _arun(self, genre: str, min_rating: float) -> str:
        return self._run(genre, min_rating)

def get_tools():
    return [
        GraphQueryTool(),
        WebSearchTool(),
        MovieRecommendationTool()
    ]
