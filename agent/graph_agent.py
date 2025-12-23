from typing import TypedDict, Annotated, List, Dict, Any
from langgraph.graph import StateGraph, END
import os
import json
import requests
from dotenv import load_dotenv

# Ensure .env is loaded
load_dotenv()

class AgentState(TypedDict):
    messages: List[Any]
    query: str
    context: str
    tool_calls: List[Dict]
    final_answer: str
    step_count: int

class MovieAgent:
    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        self.groq_model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
        self.groq_url = "https://api.groq.com/openai/v1/chat/completions"
        
        from agent.tools import get_tools
        from agent.graphrag import GraphRAG
        
        self.tools = get_tools()
        self.graphrag = GraphRAG()
        self.graph = self._create_graph()
    
    def call_llm(self, messages: List[Dict]) -> str:
        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.groq_model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 1024
        }
        
        response = requests.post(self.groq_url, headers=headers, json=payload)
        
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            return f"Error calling LLM: {response.status_code}"
    
    def _create_graph(self) -> StateGraph:
        workflow = StateGraph(AgentState)
        
        workflow.add_node("analyze_query", self.analyze_query)
        workflow.add_node("retrieve_context", self.retrieve_context)
        workflow.add_node("use_tools", self.use_tools)
        workflow.add_node("generate_answer", self.generate_answer)
        
        workflow.set_entry_point("analyze_query")
        
        workflow.add_conditional_edges(
            "analyze_query",
            self.should_retrieve_context,
            {
                "retrieve": "retrieve_context",
                "tools": "use_tools",
                "answer": "generate_answer"
            }
        )
        
        workflow.add_edge("retrieve_context", "generate_answer")
        workflow.add_edge("use_tools", "generate_answer")
        workflow.add_edge("generate_answer", END)
        
        return workflow.compile()
    
    def analyze_query(self, state: AgentState) -> AgentState:
        query = state["query"]
        
        messages = [
            {
                "role": "system",
                "content": """You are an AI assistant analyzing user queries about movies.

Determine what action to take:
- "retrieve" if the query asks about movies, actors, directors, or relationships in the knowledge graph
- "tools" if you need to use specific tools like web search or recommendations
- "answer" if you can answer directly without external data

Respond with ONLY one word: retrieve, tools, or answer"""
            },
            {
                "role": "user",
                "content": f"Query: {query}"
            }
        ]
        
        response = self.call_llm(messages)
        action = response.strip().lower()
        
        state["messages"].append({
            "role": "analysis",
            "content": f"Query analysis: {action}"
        })
        state["step_count"] += 1
        
        return state
    
    def should_retrieve_context(self, state: AgentState) -> str:
        last_message = state["messages"][-1]["content"]
        
        if "retrieve" in last_message:
            return "retrieve"
        elif "tools" in last_message:
            return "tools"
        else:
            return "answer"
    
    def retrieve_context(self, state: AgentState) -> AgentState:
        query = state["query"]
        context = self.graphrag.get_context_for_query(query)
        state["context"] = context
        
        state["messages"].append({
            "role": "retrieval",
            "content": f"Retrieved context from GraphRAG"
        })
        state["step_count"] += 1
        
        return state
    
    def use_tools(self, state: AgentState) -> AgentState:
        query = state["query"]
        
        messages = [
            {
                "role": "system",
                "content": """You are an AI assistant with access to tools.

Available tools:
1. graph_query - Execute Cypher queries against Neo4j
2. web_search - Search the web for information
3. movie_recommendation - Get movie recommendations by genre and rating

Based on the user query, decide which tool to use and with what parameters.
Respond in JSON format:
{
    "tool": "tool_name",
    "parameters": {...}
}"""
            },
            {
                "role": "user",
                "content": f"Query: {query}"
            }
        ]
        
        response = self.call_llm(messages)
        
        try:
            tool_decision = json.loads(response)
            tool_name = tool_decision.get("tool")
            parameters = tool_decision.get("parameters", {})
            
            tool = next((t for t in self.tools if t.name == tool_name), None)
            if tool:
                result = tool._run(**parameters)
                state["context"] = f"Tool: {tool_name}\nResult: {result}"
                state["tool_calls"].append({
                    "tool": tool_name,
                    "parameters": parameters,
                    "result": result
                })
        except Exception as e:
            state["context"] = f"Error using tools: {str(e)}"
        
        state["messages"].append({
            "role": "tool_use",
            "content": "Tools executed"
        })
        state["step_count"] += 1
        
        return state
    
    def generate_answer(self, state: AgentState) -> AgentState:
        query = state["query"]
        context = state.get("context", "")
        
        messages = [
            {
                "role": "system",
                "content": """You are a knowledgeable AI assistant specializing in movies.

Use the provided context to answer the user's question accurately and concisely.
If the context doesn't contain relevant information, say so politely.
Format your response in a clear, readable way."""
            },
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nUser Query: {query}\n\nProvide a helpful answer:"
            }
        ]
        
        response = self.call_llm(messages)
        state["final_answer"] = response
        
        state["messages"].append({
            "role": "answer",
            "content": response
        })
        state["step_count"] += 1
        
        return state
    
    def run(self, query: str) -> Dict[str, Any]:
        initial_state = {
            "messages": [],
            "query": query,
            "context": "",
            "tool_calls": [],
            "final_answer": "",
            "step_count": 0
        }
        
        final_state = self.graph.invoke(initial_state)
        
        return {
            "query": query,
            "answer": final_state["final_answer"],
            "steps": final_state["step_count"],
            "tool_calls": final_state["tool_calls"],
            "workflow_trace": final_state["messages"]
        }
    
    def close(self):
        self.graphrag.close()

def create_agent():
    return MovieAgent()
