# HOW TO RUN - SIMPLE GUIDE

## Prerequisites (Install These First)

1. **Python 3.9+**: Download from python.org
2. **Docker Desktop**: Download from docker.com (for Neo4j)
3. **OpenAI API Key**: Get from platform.openai.com

## Installation (5 minutes)

### 1. Extract the project folder to your Desktop

### 2. Open Terminal/Command Prompt and navigate to project:
```bash
cd ~/Desktop/agentic-ai-graphrag
```

### 3. Run the automated setup:
```bash
chmod +x setup.sh
./setup.sh
```

This will:
- Create virtual environment
- Install all dependencies
- Start Neo4j in Docker
- Initialize the knowledge graph

## Running the System (3 steps)

### Step 1: Start Neo4j (if not already running)
```bash
docker start neo4j
```

### Step 2: Start Backend API
```bash
cd backend
uvicorn main:app --reload
```

Keep this terminal open! You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Step 3: Open Web Interface

**Option A**: Direct file open
- Navigate to `frontend/index.html`
- Double-click to open in browser

**Option B**: Serve with Python (recommended)
```bash
cd ~/Desktop/agentic-ai-graphrag
python -m http.server 8080
```
Then open: http://localhost:8080/frontend/

## Test It Works

In the web interface, type:
```
What movies did Christopher Nolan direct?
```

You should see a response listing Inception, The Dark Knight, and Interstellar.

## Viewing the Graph

Open Neo4j Browser: http://localhost:7474
- Username: `neo4j`
- Password: `password` (or what you set)

Run this query to see everything:
```cypher
MATCH (n) RETURN n LIMIT 50
```

## Running Tests

```bash
python tests/test_scenarios.py
```

Should show: `5/5 tests passed (100%)`

## API Testing

Test the API directly:
```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the top rated movies?"}'
```

## Stopping Everything

1. Stop backend: Press `Ctrl+C` in the terminal
2. Stop Neo4j:
   ```bash
   docker stop neo4j
   ```

## Troubleshooting

### Backend won't start
- Check port 8000 is free
- Verify .env file exists with correct values
- Try: `pip install -r requirements.txt`

### Frontend shows errors
- Ensure backend is running on port 8000
- Check browser console for CORS errors
- Try opening in Chrome/Firefox

### Neo4j connection fails
- Verify Docker is running: `docker ps`
- Start Neo4j: `docker start neo4j`
- Wait 20 seconds for it to initialize
- Check http://localhost:7474 is accessible

### "Module not found" errors
```bash
source venv/bin/activate
pip install -r requirements.txt
```

## Quick Reference

```bash
docker start neo4j
docker stop neo4j

cd backend && uvicorn main:app --reload

python tests/test_scenarios.py

source venv/bin/activate

python -m http.server 8080
```

## File Locations

- Backend API: `backend/main.py`
- Agent Logic: `agent/graph_agent.py`
- GraphRAG: `agent/graphrag.py`
- Tools: `agent/tools.py`
- Web UI: `frontend/index.html`
- Tests: `tests/test_scenarios.py`

## URLs

- Web Interface: http://localhost:8080/frontend/
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Neo4j Browser: http://localhost:7474

## Example Queries to Try

1. "What movies did Christopher Nolan direct?"
2. "Who acted in The Godfather?"
3. "Recommend Drama movies with rating above 9.0"
4. "Tell me about Interstellar"
5. "What is the highest rated movie?"

## Need More Help?

Read the detailed guides:
- `QUICKSTART.md` - Detailed setup instructions
- `README.md` - Complete project documentation
- `VIDEO_SCRIPT.md` - Video presentation guide
- `PROJECT_SUMMARY.md` - Project overview

## Success Checklist

- [ ] Neo4j running (check http://localhost:7474)
- [ ] Backend running (check http://localhost:8000/health)
- [ ] Web UI responding to queries
- [ ] Tests passing (5/5)
- [ ] Graph visible in Neo4j Browser

If all checked, you're ready to demo! 🎉
