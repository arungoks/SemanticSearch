"""
FastAPI wrapper for the AI Shop Assistant Agent
Run with: uvicorn api:app --reload
"""
import json
import sys
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_community.llms import Ollama
from langchain_classic.agents import initialize_agent, AgentType

# Ensure tools are importable
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from tools.search_tool import ProductSearchTool
from tools.shipping_tool import ShippingCalculatorTool

# --- Pydantic Models for API ---
class SearchRequest(BaseModel):
    query: str
    
class SearchResponse(BaseModel):
    success: bool
    query: str
    data: list | dict | None = None
    error: str | None = None

# --- Initialize Agent (once at startup) ---
print("🔌 Initializing LLM and Agent...")
# Using LLaMA 3 as it proved more reliable for JSON output
llm = Ollama(model="llama3:latest", temperature=0)
search_tool = ProductSearchTool(llm_model=llm)
shipping_tool = ShippingCalculatorTool()
tools = [search_tool, shipping_tool]

AGENT_PREFIX = """You are a backend API agent that returns JSON data.

YOUR TASK:
1. Call 'product_search' with the user's query to get REAL product data.
2. Call 'shipping_calculator' with one price to learn the shipping rate (it's 10% of price).
3. Take the ACTUAL JSON from product_search and add a "shipping_cost" field to EACH SKU.
   - shipping_cost = price * 0.10

CRITICAL RULES:
- Use the REAL data from product_search. Do NOT invent or make up data.
- Add shipping_cost to every SKU based on its actual price.
- Output the enriched JSON with "Final Answer:" prefix.

Example output format:
Final Answer: [the actual product JSON with shipping_cost added to each SKU]
"""

agent = initialize_agent(
    tools,
    llm,
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    verbose=True,
    handle_parsing_errors=True,
    agent_kwargs={'prefix': AGENT_PREFIX}
)
print("✅ Agent initialized successfully!")

# --- FastAPI App ---
app = FastAPI(
    title="AI Shop Assistant API",
    description="Semantic search for products with automatic shipping calculation",
    version="1.0.0"
)

# Enable CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "AI Shop Assistant API is running", "docs": "/docs"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "model": "llama3:latest"}

@app.post("/search", response_model=SearchResponse)
def search_products(request: SearchRequest):
    """
    Search for products using natural language.
    
    Examples:
    - "find denim jackets for women"
    - "show me blue shirts for men under $50"
    - "get oversized winter jackets"
    """
    try:
        # Run the agent
        # Passing input as a dict as required by LangChain 1.2+
        response = agent.invoke({"input": request.query})
        raw_output = response.get('output', '')
        
        # Clean up markdown code blocks if present (often added by LLMs)
        clean_json_str = raw_output.replace("```json", "").replace("```", "").strip()
        
        # Try to parse as JSON
        try:
            data = json.loads(clean_json_str)
            return SearchResponse(
                success=True,
                query=request.query,
                data=data
            )
        except json.JSONDecodeError:
            # Return raw output if not valid JSON, but still successful execution
            return SearchResponse(
                success=True,
                query=request.query,
                data={"raw_response": raw_output, "message": "Agent did not return strict JSON"}
            )
            
    except Exception as e:
        # Return error response
        return SearchResponse(
            success=False,
            query=request.query,
            error=str(e)
        )

if __name__ == "__main__":
    import uvicorn
    # Use port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)
