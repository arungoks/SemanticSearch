"""
Terminal Interface for LangGraph Agent
Run with: py graph_agent.py
"""
import sys
import os
import json
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langchain_community.llms import Ollama

# Add parent dir to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.search_tool import ProductSearchTool

# --- 1. Define State ---
class AgentState(TypedDict):
    query: str
    products: List[dict]
    error: str | None

from tools.shipping_tool import ShippingCalculatorTool

# --- 2. Initialize ---
print("🔌 Initializing Graph Agent...")
llm = Ollama(model="gemma3:4b", temperature=0)
search_tool = ProductSearchTool(llm_model=llm)
shipping_tool = ShippingCalculatorTool() # Initialize tool

# --- 3. Nodes ---
def search_node(state: AgentState):
    print(f"\n🔎 Searching for: '{state['query']}'...")
    try:
        json_output = search_tool.run(state['query'])
        try:
            products = json.loads(json_output)
            if isinstance(products, dict): products = [products]
            
            # Print summary for user
            print(f"✅ Found {len(products)} product(s) (with {sum(len(p.get('sku_list',[])) for p in products)} SKUs)")
            return {"products": products}
        except:
            return {"products": [], "error": "Invalid JSON from search tool"}
    except Exception as e:
        return {"products": [], "error": str(e)}

def enrich_node(state: AgentState):
    print("🚚 Calculating shipping costs using Tool...")
    products = state['products']
    
    for product in products:
        for sku in product.get('sku_list', []):
            price = sku.get('price', 0)
            
            # Use the Tool Programmatically!
            # The tool expects a string like "45.0" and returns semantic text.
            # But here we just want the logic. 
            # Ideally, tools return structured data, but your tool returns text: 
            # "The shipping cost for an item priced at $45.00 is $4.50"
            
            # For this graph: We can regex match the output OR just duplicate logic.
            # Agentic way: Run tool, parse output.
            
            tool_output = shipping_tool.run(str(price))
            
            # Extract number from tool output (e.g. "...is $4.50")
            import re
            matches = re.findall(r"\$(\d+\.\d{2})", tool_output)
            if matches:
                cost = float(matches[-1]) # The last money value is the cost
            else:
                cost = 0.0
                
            sku['shipping_cost'] = cost
            
    return {"products": products}

# --- 4. Build Graph ---
workflow = StateGraph(AgentState)
workflow.add_node("search", search_node)
workflow.add_node("enrich", enrich_node)
workflow.set_entry_point("search")
workflow.add_edge("search", "enrich")
workflow.add_edge("enrich", END)
app_graph = workflow.compile()

# --- 5. Interactive Loop ---
def main():
    print("\n" + "="*60)
    print("🤖 LangGraph Agent (No Loops, Pure Logic)")
    print("Try: 'Find oversized denim jackets for women'")
    print("="*60)
    
    while True:
        user_input = input("\nUser: ")
        if user_input.lower() in ["quit", "exit"]:
            break
            
        initial_state = {"query": user_input, "products": [], "error": None}
        result = app_graph.invoke(initial_state)
        
        if result.get("error"):
            print(f"❌ Error: {result['error']}")
        else:
            print("\n📢 Final Result (Enriched JSON):")
            print(json.dumps(result['products'], indent=2))

if __name__ == "__main__":
    main()
