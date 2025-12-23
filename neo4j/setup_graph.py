import os
from neo4j import GraphDatabase
from dotenv import load_dotenv
import time
import requests

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
HUGGINGFACE_API_KEY = os.getenv("HUGGINGFACE_API_KEY")

def read_cypher_file(filepath):
    with open(filepath, 'r') as f:
        return f.read()

def execute_cypher_file(driver, filepath):
    queries = read_cypher_file(filepath)
    with driver.session() as session:
        for query in queries.split(';'):
            query = query.strip()
            if query:
                try:
                    session.run(query)
                    print(f"✓ Executed query")
                except Exception as e:
                    print(f"✗ Error: {e}")

def generate_embeddings(driver):
    embedding_model = "sentence-transformers/all-MiniLM-L6-v2"
    # Use the HF router endpoint (new routing layer) as recommended by the API
    api_url = f"https://router.huggingface.co/api/models/{embedding_model}"
    headers = {"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"}
    
    with driver.session() as session:
        movies = session.run("MATCH (m:Movie) RETURN m.id as id, m.title as title, m.plot as plot").data()
        
        print(f"\nGenerating embeddings for {len(movies)} movies using Hugging Face...")
        for movie in movies:
            text = f"{movie['title']}. {movie['plot']}"
            
            response = requests.post(
                api_url,
                headers=headers,
                json={"inputs": text, "options": {"wait_for_model": True}}
            )
            
            if response.status_code == 200:
                embedding = response.json()
                # HF may return nested lists; flatten to a single vector if needed
                if isinstance(embedding, list) and len(embedding) > 0:
                    embedding = embedding[0] if isinstance(embedding[0], list) else embedding

                session.run(
                    "MATCH (m:Movie {id: $id}) SET m.embedding = $embedding",
                    id=movie['id'],
                    embedding=embedding
                )
                print(f"✓ Generated embedding for: {movie['title']}")
            else:
                # Print response body for debugging (410 often indicates endpoint/model unavailable)
                try:
                    error_text = response.text
                except Exception:
                    error_text = str(response.status_code)

                # Try local fallback using sentence-transformers if available
                try:
                    from sentence_transformers import SentenceTransformer
                    print(f"→ Trying local fallback for: {movie['title']}")
                    local_model = SentenceTransformer(embedding_model)
                    local_emb = local_model.encode(text).tolist()
                    session.run(
                        "MATCH (m:Movie {id: $id}) SET m.embedding = $embedding",
                        id=movie['id'],
                        embedding=local_emb
                    )
                    print(f"✓ Generated embedding locally for: {movie['title']}")
                except Exception as local_e:
                    print(f"✗ Failed for {movie['title']}: {response.status_code} - {error_text}; local fallback error: {local_e}")
            
            time.sleep(0.5)

def verify_setup(driver):
    with driver.session() as session:
        movie_count = session.run("MATCH (m:Movie) RETURN count(m) as count").single()['count']
        person_count = session.run("MATCH (p:Person) RETURN count(p) as count").single()['count']
        relationship_count = session.run("MATCH ()-[r]->() RETURN count(r) as count").single()['count']
        
        print("\n" + "="*50)
        print("KNOWLEDGE GRAPH SETUP COMPLETE")
        print("="*50)
        print(f"Movies: {movie_count}")
        print(f"People: {person_count}")
        print(f"Relationships: {relationship_count}")
        print("="*50)

def main():
    if not HUGGINGFACE_API_KEY:
        print("Error: HUGGINGFACE_API_KEY not found in environment")
        return
    
    if not NEO4J_PASSWORD:
        print("Error: NEO4J_PASSWORD not found in environment")
        return
    
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    
    try:
        driver.verify_connectivity()
        print("✓ Connected to Neo4j")
    except Exception as e:
        print(f"✗ Failed to connect to Neo4j: {e}")
        return
    
    print("\n1. Creating schema...")
    execute_cypher_file(driver, "neo4j/schema.cypher")
    
    print("\n2. Loading sample data...")
    execute_cypher_file(driver, "neo4j/sample_data.cypher")
    
    print("\n3. Generating embeddings with Hugging Face (FREE)...")
    generate_embeddings(driver)
    
    verify_setup(driver)
    
    driver.close()

if __name__ == "__main__":
    main()
