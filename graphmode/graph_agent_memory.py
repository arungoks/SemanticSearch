"""
LangGraph Agent with Memory (Conversational Search)
Run with: py graph_agent_memory.py

Flow:
User Input -> [Reformulate Query] -> [Search] -> [Enrich] -> Output
                   ^       |
                   |_______|
                  (History)
"""
import sys
import os
import json
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langchain_community.llms import Ollama
from langchain_core.messages import HumanMessage, AIMessage

# Add parent dir to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.search_tool import ProductSearchTool
from tools.shipping_tool import ShippingCalculatorTool

# --- 1. Define State ---
class AgentState(TypedDict):
    input: str                  # Raw user input ("make them red")
    chat_history: List[str]     # Previous turns
    search_query: str           # The actual query sent to tool ("red shirts")
    products: List[dict]
    error: str | None

# --- 2. Initialize ---
from tools.query_refiner_tool import QueryRefinerTool

# --- 2. Initialize ---
print("🔌 Initializing Memory Agent...")
llm = Ollama(model="llama3:latest", temperature=0) # Smart model for rewriting
search_tool = ProductSearchTool(llm_model=llm)
shipping_tool = ShippingCalculatorTool()
query_refiner = QueryRefinerTool(model_name="llama3:latest")

# --- 3. Nodes ---

def reformulate_node(state: AgentState):
    """
    Uses QueryRefinerTool to rewrite the user input into a standalone structured query.
    """
    print(f"\n🤔 Thinking about context...")
    history = state.get('chat_history', [])
    user_input = state['input']
    
    # Context window
    context_str = "\n".join(history[-4:])
    
    # Use the Tool
    cleaned_query = query_refiner.run({
        "query": user_input, 
        "history_context": context_str
    })
    
    print(f"   -> Rewrote '{user_input}' to '{cleaned_query}'")
    
    return {"search_query": cleaned_query}

def search_node(state: AgentState):
    query = state['search_query']
    print(f"🔎 Searching for: '{query}'...")
    
    try:
        json_output = search_tool.run(query)
        try:
            products = json.loads(json_output)
            if isinstance(products, dict): products = [products]
            print(f"✅ Found {len(products)} products")
            return {"products": products}
        except:
            return {"products": [], "error": "Invalid JSON"}
    except Exception as e:
        return {"products": [], "error": str(e)}

def enrich_node(state: AgentState):
    print("🚚 Calculating shipping costs...")
    products = state['products']
    import re
    
    for product in products:
        for sku in product.get('sku_list', []):
            price = sku.get('price', 0)
            
            # Use Tool
            tool_output = shipping_tool.run(str(price))
            matches = re.findall(r"\$(\d+\.\d{2})", tool_output)
            if matches:
                 sku['shipping_cost'] = float(matches[-1])
            else:
                 sku['shipping_cost'] = 0.0
                 
    return {"products": products}

# --- 4. Build Graph ---
workflow = StateGraph(AgentState)

workflow.add_node("reformulate", reformulate_node)
workflow.add_node("search", search_node)
workflow.add_node("enrich", enrich_node)

workflow.set_entry_point("reformulate")

workflow.add_edge("reformulate", "search")
workflow.add_edge("search", "enrich")
workflow.add_edge("enrich", END)

app_graph = workflow.compile()

# --- 5. Interactive Loop ---
def main():
    print("\n" + "="*60)
    print("🧠 Conversational Agent (Memory Enabled)")
    print("Try: 'Find blue shirts' -> then 'what about red ones?'")
    print("="*60)
    
    # We maintain history outside the graph execution for this simple loop
    # In a real app, you might persist this.
    chat_history = []
    
    while True:
        user_input = input("\nUser: ")
        if user_input.lower() in ["quit", "exit"]:
            break
            
        initial_state = {
            "input": user_input,
            "chat_history": chat_history,
            "search_query": "",
            "products": [],
            "error": None
        }
        
        result = app_graph.invoke(initial_state)
        
        # Update history
        chat_history.append(f"User: {user_input}")
        # Ideally append AI summary, but for search context, user intent is key
        
        if result.get("error"):
            print(f"❌ Error: {result['error']}")
        else:
            print("\n📢 Final Result:")
            for p in result['products']:
                print(f"\n📦 PRODUCT: {p.get('title')} (ID: {p.get('product_id')})")
                print(f"   Desc: {p.get('description')}")
                
                for sku in p.get('sku_list', []):
                    print(f"   Success! 🏷️  SKU: {sku.get('sku_id')}")
                    print(f"       • Attributes: {sku.get('attributes')}")
                    print(f"       • Price: ${sku.get('price')}  |  Shipping: ${sku.get('shipping_cost')}")
                    print("-" * 40)

if __name__ == "__main__":
    main()
