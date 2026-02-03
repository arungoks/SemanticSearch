from typing import Type, List
from pydantic import BaseModel, Field
from langchain_classic.tools import BaseTool
from langchain_community.llms import Ollama

class QueryRefinerInput(BaseModel):
    query: str = Field(description="The user's latest input")
    history_context: str = Field(description="Conversation history as a string")

class QueryRefinerTool(BaseTool):
    name: str = "query_refiner"
    description: str = "Refines a search query by merging user input with conversation context to extract structured keywords (e.g., Color, Fit, Material)."
    args_schema: Type[BaseModel] = QueryRefinerInput
    
    llm: Ollama = None

    def __init__(self, model_name="llama3:latest"):
        super().__init__()
        self.llm = Ollama(model=model_name, temperature=0)

    def _run(self, query: str, history_context: str = ""):
        """
        Uses LLM to reconstruct the search query from context.
        """
        prompt = f"""
        TASK: Convert conversation context into a simple SEARCH QUERY STRING.
        
        INSTRUCTIONS:
        1. Extract attributes: Product Type, Gender, Material, Color, Fit, Size.
        2. Combine them into a single string (e.g. "Blue Denim Jacket Women").
        3. CRITICAL: Output ONLY the string. No "Here is...", no quotes, no explanations.
        
        Context History:
        {history_context}
        
        Latest Input: {query}
        
        Search Query:
        """
        
        response = self.llm.invoke(prompt)
        return response.strip().replace('"', '')

    def _arun(self, query: str):
        raise NotImplementedError("Async not implemented")
