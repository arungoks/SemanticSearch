import json
from langchain_community.embeddings import OllamaEmbeddings
from langchain_elasticsearch import ElasticsearchStore
from langchain_core.documents import Document

# 1. Load the dataset you generated
try:
    with open("inventory_data.json", "r") as f:
        raw_products = json.load(f)
    print(f"Loaded {len(raw_products)} parent products from file.")
except FileNotFoundError:
    print("Error: 'inventory_data.json' not found. Did you run the generator script?")
    exit()

# 2. Flatten: Create one Document per SKU
documents = []

for product in raw_products:
    for sku in product['sku_list']:
        
        # FEATURE ENGINEERING:
        # Combine Parent Title + SKU attributes into the text for the vector.
        # This allows queries like "Red Cotton Shirt" to find this specific SKU.
        content_text = (
            f"{product['title']} - {sku['attributes'].get('color', '')} "
            f"{sku['attributes'].get('size', '')}. "
            f"{product['description']} "
            f"Category: {product['category']} for {product['subcategory']}."
        )

        # METADATA:
        # We unpack attributes to the top level for the Agent to filter easily.
        metadata = {
            "product_id": product['product_id'],
            "sku_id": sku['sku_id'],
            "title": product['title'],
            "price": sku['price'],
            "stock_status": sku['stock_status'], # Important for filtering
            "category": product['category'],
            "subcategory": product['subcategory'],
            **sku['attributes'] # Flattens color, size, etc.
        }

        doc = Document(page_content=content_text, metadata=metadata)
        documents.append(doc)

print(f"Prepared {len(documents)} SKU documents for indexing.")

# 3. Initialize Ollama Embeddings
embeddings = OllamaEmbeddings(model="nomic-embed-text") 

# 4. Connect and Index
es_url = "http://localhost:9200" 
index_name = "product_index"

print(f"Indexing to {es_url}... this may take a minute.")

try:
    vector_store = ElasticsearchStore.from_documents(
        documents=documents,
        embedding=embeddings,
        es_url=es_url,
        index_name=index_name
    )
    print(f"✅ Success! Data indexed in '{index_name}'.")
except Exception as e:
    print(f"❌ Error connecting to ElasticSearch: {e}")