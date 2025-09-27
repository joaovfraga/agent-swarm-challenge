import asyncio
import json
from pathlib import Path
import sys
import os

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.services.rag_service import RAGService


async def setup_rag():
    print("Setting up RAG system...")
    
    # Load scraped documents
    docs_file = Path("data/raw/infinitepay_pages/infinitepay_docs.json")
    
    if not docs_file.exists():
        print("Error: infinitepay_docs.json not found. Run scraping first.")
        return
    
    with open(docs_file, 'r', encoding='utf-8') as f:
        raw_documents = json.load(f)
    
    print(f"Loaded {len(raw_documents)} documents")
    
    # Initialize RAG service
    rag_service = RAGService()
    
    # Format documents for RAG
    formatted_docs = []
    for doc in raw_documents:
        if doc.get("content") and len(doc["content"]) > 100:  # Skip empty/short docs
            formatted_docs.append({
                "content": doc["content"],
                "source": doc["product_type"],
                "url": doc["url"],
                "title": doc["title"]
            })
    
    print(f"Processing {len(formatted_docs)} valid documents...")
    
    # Add documents to ChromaDB
    await rag_service.add_documents(formatted_docs)
    
    # Test RAG search
    print("\nTesting RAG search...")
    test_queries = [
        "maquininha smart fees",
        "taxa cartão crédito", 
        "como funciona pix"
    ]
    
    for query in test_queries:
        results = await rag_service.search(query, top_k=2)
        print(f"Query: '{query}' - Found {len(results)} results")
        if results:
            print(f"  Best match: {results[0]['source']} (similarity: {results[0]['similarity']:.2f})")
    
    # Show collection info
    info = rag_service.get_collection_info()
    print(f"\nRAG setup complete!")
    print(f"Collection: {info['collection_name']}")
    print(f"Documents: {info['document_count']}")
    print(f"Ready for knowledge queries!")


if __name__ == "__main__":
    asyncio.run(setup_rag())