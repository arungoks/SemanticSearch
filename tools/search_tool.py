import json
from typing import Type
from pydantic import BaseModel, Field
from langchain_classic.tools import BaseTool
from langchain_classic.chains.query_constructor.base import AttributeInfo 
from langchain_classic.retrievers.self_query.base import SelfQueryRetriever
from langchain_community.embeddings import OllamaEmbeddings
from langchain_elasticsearch import ElasticsearchStore

# 1. Input Schema
class SearchInput(BaseModel):
    query: str = Field(description="The full natural language search query, e.g., 'blue men's shirt'")

# 2. Class-Based Tool
class ProductSearchTool(BaseTool):
    name: str = "product_search"
    description: str = "Useful for finding product details. Returns results in JSON format."
    args_schema: Type[BaseModel] = SearchInput
    
    vector_store: ElasticsearchStore = None
    retriever: SelfQueryRetriever = None

    def __init__(self, llm_model):
        super().__init__()
        
        embeddings = OllamaEmbeddings(model="nomic-embed-text")
        self.vector_store = ElasticsearchStore(
            es_url="http://localhost:9200",
            index_name="product_index",
            embedding=embeddings
        )

        metadata_field_info = [
            AttributeInfo(name="category", description="Category: ['Apparel', 'Toys']", type="string"),
            AttributeInfo(name="subcategory", description="Subcategory: ['Men', 'Women', 'Kids', 'Boys', 'Girls']", type="string"),
            AttributeInfo(name="price", description="Price", type="float"),
            AttributeInfo(name="stock_status", description="Status: ['in_stock', 'out_of_stock', 'low_stock']", type="string"),
            AttributeInfo(name="color", description="Color of the product. EXACT MATCH REQUIRED. If query mentions 'blue', filter color='Blue'. Values: 'Red', 'Blue', 'Yellow', 'Black', 'Green', 'Pink', 'White'", type="string"),            
            AttributeInfo(name="material", description="Material (e.g., Denim, Cotton, Wool, Silk, Polyester)", type="string"),
            AttributeInfo(name="season", description="Season. Valid values: 'Summer'(hot),'Winter'(cold, freezing),'Autumn'(windy),'Spring', Filter using exact values like 'Winter' not 'cold'.", type="string"),
            AttributeInfo(name="size", description="Size of the product. Valid values: 'S' (small), 'M' (medium), 'L' (large), 'XL' (extra large). Filter using exact values like 'L' not 'large'.", type="string"),
            AttributeInfo(name="design", description="Design pattern (e.g., Striped, Patterned, Checkered)", type="string"),
            AttributeInfo(name="fit", description="Fit style. Values: 'Slim Fit', 'Oversized', 'Regular Fit', 'Relaxed Fit'. Use 'Oversized' when user says 'oversized'.", type="string"),
        ]

        self.retriever = SelfQueryRetriever.from_llm(
            llm_model,
            self.vector_store,
            "Description of apparel and toys",
            metadata_field_info,
            verbose=True
        )

    def _run(self, query: str):
        """Executes the search and returns grouped JSON."""
        try:
            # 1. Get raw documents from Elastic
            results = self.retriever.invoke(query)
            
            if not results:
                return json.dumps([]) # Return empty JSON array
            
            # 2. Grouping Logic
            grouped_products = {}

            for doc in results:
                meta = doc.metadata
                pid = meta.get("product_id")

                # If this is a new Product ID, initialize the parent object
                if pid not in grouped_products:
                    grouped_products[pid] = {
                        "product_id": pid,
                        "title": meta.get("title", "").split(" - ")[0], # clean title
                        "description": doc.page_content, # or meta.get('description') if indexed
                        "category": meta.get("category"),
                        "subcategory": meta.get("subcategory"),
                        "sku_list": []
                    }

                # 3. Build the SKU object
                # Extract strict SKU attributes (exclude product-level metadata)
                sku_attributes = {
                    k: v for k, v in meta.items() 
                    if k in ["color", "size", "material", "season", "design", "fit", "age_group", "educational"]
                }

                sku_entry = {
                    "sku_id": meta.get("sku_id"),
                    "price": meta.get("price"),
                    "stock_status": meta.get("stock_status"),
                    "attributes": sku_attributes
                }

                # Add SKU to the correct Parent
                grouped_products[pid]["sku_list"].append(sku_entry)

            # 4. Convert dict values to list and dump to JSON
            final_output = list(grouped_products.values())
            return json.dumps(final_output, indent=2)
            
        except Exception as e:
            return json.dumps({"error": str(e)})

    def _arun(self, query: str):
        raise NotImplementedError("Async not implemented")