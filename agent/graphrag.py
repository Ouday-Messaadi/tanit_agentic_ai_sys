from neo4j import GraphDatabase
import os
from typing import List, Dict, Any
import requests

class GraphRAG:
    def __init__(self):
        self.neo4j_driver = GraphDatabase.driver(
            os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            auth=(
                os.getenv("NEO4J_USER", "neo4j"),
                os.getenv("NEO4J_PASSWORD")
            )
        )
        self.hf_api_key = os.getenv("HUGGINGFACE_API_KEY")
        self.embedding_model = "sentence-transformers/all-MiniLM-L6-v2"
        self.embedding_api_url = f"https://api-inference.huggingface.co/pipeline/feature-extraction/{self.embedding_model}"
    
    def generate_embedding(self, text: str) -> List[float]:
        headers = {"Authorization": f"Bearer {self.hf_api_key}"}
        
        response = requests.post(
            self.embedding_api_url,
            headers=headers,
            json={"inputs": text, "options": {"wait_for_model": True}}
        )
        
        if response.status_code == 200:
            embedding = response.json()
            if isinstance(embedding, list) and len(embedding) > 0:
                return embedding[0] if isinstance(embedding[0], list) else embedding
            return embedding
        else:
            print(f"Error generating embedding: {response.status_code}")
            return [0.0] * 384
    
    def vector_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        # Vector search disabled - HuggingFace embeddings are returning zero vectors
        # Use full-text search instead which is more reliable
        return []
        
        # Original code below (disabled):
        # query_embedding = self.generate_embedding(query)
        
        cypher_query = """
        CALL db.index.vector.queryNodes('movie_embeddings', $top_k, $embedding)
        YIELD node, score
        RETURN node.title as title, node.plot as plot, node.year as year, 
               node.rating as rating, score
        ORDER BY score DESC
        """
        
        with self.neo4j_driver.session() as session:
            result = session.run(
                cypher_query,
                embedding=query_embedding,
                top_k=top_k
            )
            return [dict(record) for record in result]
    
    def graph_traversal(self, entity: str, relationship_type: str = None) -> List[Dict[str, Any]]:
        if relationship_type:
            cypher_query = """
            MATCH (m:Movie {title: $entity})-[r]->(related)
            WHERE type(r) = $rel_type
            RETURN related.name as name, related.title as title, type(r) as relationship
            LIMIT 10
            """
            params = {"entity": entity, "rel_type": relationship_type}
        else:
            cypher_query = """
            MATCH (m:Movie {title: $entity})-[r]->(related)
            RETURN related.name as name, related.title as title, type(r) as relationship
            LIMIT 10
            """
            params = {"entity": entity}
        
        with self.neo4j_driver.session() as session:
            result = session.run(cypher_query, **params)
            return [dict(record) for record in result]
    
    def hybrid_search(self, query: str, top_k: int = 3) -> Dict[str, Any]:
        # Skip vector search if embeddings aren't available
        # Just use full-text search which is more reliable
        
        full_text_cypher = """
        CALL db.index.fulltext.queryNodes('movie_search', $search_query)
        YIELD node, score
        RETURN node.title as title, node.plot as plot, node.year as year,
               node.rating as rating, score
        LIMIT $top_k
        """
        
        with self.neo4j_driver.session() as session:
            result = session.run(full_text_cypher, search_query=query, top_k=top_k)
            fulltext_results = [dict(record) for record in result]
        
        return {
            "vector_results": [],  # Skip vector search
            "fulltext_results": fulltext_results
        }
    
    def get_context_for_query(self, query: str) -> str:
        hybrid_results = self.hybrid_search(query, top_k=3)
        
        context_parts = ["RETRIEVED CONTEXT FROM KNOWLEDGE GRAPH:\n"]
        
        context_parts.append("\n--- Search Results ---")
        for i, result in enumerate(hybrid_results["fulltext_results"], 1):
            context_parts.append(
                f"{i}. {result['title']} ({result['year']}) - Rating: {result['rating']}\n"
                f"   Plot: {result['plot']}\n"
                f"   Relevance Score: {result['score']:.4f}"
            )
        
        # Use first fulltext result for graph traversal instead of vector results
        if hybrid_results["fulltext_results"]:
            top_movie = hybrid_results["fulltext_results"][0]['title']
            traversal_results = self.graph_traversal(top_movie)
            
            if traversal_results:
                context_parts.append(f"\n--- Related Entities for '{top_movie}' ---")
                for result in traversal_results:
                    name = result.get('name') or result.get('title', 'Unknown')
                    context_parts.append(
                        f"- {name} ({result['relationship']})"
                    )
        
        return "\n".join(context_parts)
    
    def close(self):
        self.neo4j_driver.close()
