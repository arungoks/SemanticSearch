"""
LangGraph API Implementation
Architecture: Explicit State Machine (Start -> Search -> Enrich -> End)
No LLM routing required for the core flow.
"""
import sys
import os
import json
from typing import TypedDict, List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langgraph.graph import StateGraph, END

# Add parent dir to sys.path to import tools
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.search_tool import ProductSearchTool
from tools.shipping_tool import ShippingCalculatorTool
from langchain_community.llms import Ollama

# --- 1. Define State ---
class AgentState(TypedDict):
    query: str
    products: List[dict]  # The list of products found
    error: str | None

# --- 2. Initialize Resources ---
print("🔌 Initializing (Graph Mode)...")
llm = Ollama(model="llama3:latest", temperature=0) 
search_tool = ProductSearchTool(llm_model=llm)
shipping_tool = ShippingCalculatorTool()

# --- 3. Define Nodes ---

def search_node(state: AgentState):
    """
    Step 1: Execute the search tool. 
    The tool returns a JSON string, which we parse into a list.
    """
    print(f"--- [Node: Search] Executing for query: {state['query']} ---")
    try:
        # Check if query is empty
        if not state['query'].strip():
            return {"products": [], "error": "Empty Query"}

        # Run the tool directly (no LLM decision needed)
        json_output = search_tool.run(state['query'])
        
        # Parse result
        try:
            products = json.loads(json_output)
            # Handle case where tool returns a dict wrapped in a list or just a dict
            if isinstance(products, dict):
                 products = [products]
            return {"products": products, "error": None}
        except json.JSONDecodeError:
             return {"products": [], "error": "Search tool returned invalid JSON"}

    except Exception as e:
        return {"products": [], "error": str(e)}

def enrich_node(state: AgentState):
    """
    Step 2: Calculate Shipping for every SKU.
    Uses shipping_tool via regex parsing.
    """
    print(f"--- [Node: Enrich] Calculating shipping for {len(state['products'])} products ---")
    products = state['products']
    import re
    
    for product in products:
        sku_list = product.get('sku_list', [])
        for sku in sku_list:
            price = sku.get('price', 0)
            
            # Agentic Tool Call
            tool_output = shipping_tool.run(str(price))
            
            # Extract result
            # Output format: "The shipping cost for an item priced at $XX.XX is $YY.YY"
            matches = re.findall(r"\$(\d+\.\d{2})", tool_output)
            if matches:
                 sku['shipping_cost'] = float(matches[-1])
            else:
                 sku['shipping_cost'] = 0.0
            
    return {"products": products}

# --- 4. Build Graph ---
workflow = StateGraph(AgentState)

# Add nodes
workflow.add_node("search", search_node)
workflow.add_node("enrich", enrich_node)

# Define edges (The explicit flow)
workflow.set_entry_point("search")
workflow.add_edge("search", "enrich")
workflow.add_edge("enrich", END)

# Compile the graph
app_graph = workflow.compile()


# --- 5. FastAPI Wrapper ---
app = FastAPI(title="AI Shop Graph API (LangGraph)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SearchRequest(BaseModel):
    query: str

@app.post("/search")
def search(req: SearchRequest):
    # Initialize state
    initial_state = {"query": req.query, "products": [], "error": None}
    
    # Run the graph
    result = app_graph.invoke(initial_state)
    
    if result.get("error"):
        raise HTTPException(status_code=500, detail=result["error"])
        
    return {
        "success": True, 
        "query": req.query, 
        "data": result["products"]
    }

if __name__ == "__main__":
    import uvicorn
    # Running on a different port (8001) to avoid conflict with existing agent
    uvicorn.run(app, host="0.0.0.0", port=8001)
