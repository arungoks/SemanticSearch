import sys
import os
import json
from langchain_community.llms import Ollama
from langchain_classic.agents import initialize_agent, AgentType
# Ensure tools are importable
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from tools.search_tool import ProductSearchTool
from tools.shipping_tool import ShippingCalculatorTool

# --- 1. CONFIGURATION: SIMPLIFIED PROMPT ---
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

def main():
    # 2. Initialize the LLM
    print("🔌 Connecting to Ollama (LLaMA 3 - Better Multi-Step Reasoning)...")
    llm = Ollama(model="llama3:latest", temperature=0)

    # 3. Instantiate Tools
    search_tool = ProductSearchTool(llm_model=llm) 
    shipping_tool = ShippingCalculatorTool()

    tools = [search_tool, shipping_tool]

    # 4. Create the Agent
    print("🤖 Building the Backend Agent...")
    agent = initialize_agent(
        tools,
        llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True, 
        handle_parsing_errors=True,
        agent_kwargs={
            'prefix': AGENT_PREFIX
        }
    )

    # 5. Interactive Loop
    print("\n" + "="*60)
    print("🚀 API AGENT ONLINE")
    print("Mode: SKU-Level JSON Injection")
    print("Try: 'Find blue shirts and show shipping for each'")
    print("="*60)

    while True:
        try:
            user_input = input("\nUser Input: ")
            if user_input.lower() in ["quit", "exit"]:
                print("Exiting...")
                break
            
            if not user_input.strip():
                continue

            # Run the agent
            response = agent.invoke({"input": user_input})
            
            # --- FRONTEND SIMULATION ---
            raw_output = response['output']
            
            # Clean up markdown code blocks if the LLM adds them
            clean_json_str = raw_output.replace("```json", "").replace("```", "").strip()
            
            try:
                final_data = json.loads(clean_json_str)
                print(f"\n✅ Valid JSON Output (SKU Enriched):")
                print(json.dumps(final_data, indent=2))
            except json.JSONDecodeError:
                print(f"\n⚠️ Warning: Agent returned invalid JSON. Raw Output:\n{raw_output}")

        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"❌ System Error: {e}")

if __name__ == "__main__":
    main()