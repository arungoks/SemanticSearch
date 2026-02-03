# Semantic Search Engine

A powerful semantic search application built using **LangChain** and **LangGraph**. This project leverages intelligent agents and vector embeddings to provide accurate, context-aware search results.

## Key Features

*   **Graph-based Architecture**: Utilizes `LangGraph` for stateful multi-step reasoning and query processing.
*   **Semantic Understanding**: Goes beyond keyword matching to understand the user's intent.
*   **Intelligent Tools**: Includes custom tools for query refinement and data retrieval.
*   **API Interface**: Exposes functionality via a robust API (see `api.py`).

## Project Structure

*   `graphmode/`: Contains the core usage of LangGraph agents and memory management.
*   `tools/`: Custom tools for the agent (e.g., query refiner).
*   `ui/`: User interface components (Streamlit/Frontend).
*   `indexData.py` & `generateDataSet.py`: Utilities for data generation and indexing.

## Getting Started

1.  Clone the repository.
2.  Install dependencies (ensure you have a `requirements.txt` or similar setup).
3.  Run the API server:
    ```bash
    python api.py
    ```
