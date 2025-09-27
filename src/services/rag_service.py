import os
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
from langchain.text_splitter import RecursiveCharacterTextSplitter

from src.config.settings import settings


class RAGService:
    def __init__(self):
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.rag_chunk_size,
            chunk_overlap=settings.rag_chunk_overlap
        )
        
        # Initialize ChromaDB
        os.makedirs(settings.chroma_db_path, exist_ok=True)
        self.chroma_client = chromadb.PersistentClient(path=settings.chroma_db_path)
        
        try:
            self.collection = self.chroma_client.get_collection(settings.chroma_collection_name)
        except:
            self.collection = self.chroma_client.create_collection(
                name=settings.chroma_collection_name,
                metadata={"description": "InfinitePay knowledge base"}
            )

    async def add_documents(self, documents: List[Dict[str, Any]]):
        """Add documents to the knowledge base"""
        for doc in documents:
            chunks = self.text_splitter.split_text(doc["content"])
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{doc['source']}_{i}"
                embedding = self.embedding_model.encode([chunk])[0].tolist()
                
                self.collection.add(
                    embeddings=[embedding],
                    documents=[chunk],
                    metadatas=[{
                        "source": doc["source"],
                        "url": doc.get("url", ""),
                        "chunk_index": i,
                        "title": doc.get("title", "")
                    }],
                    ids=[chunk_id]
                )

    async def search(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """Search knowledge base for relevant information"""
        top_k = top_k or settings.rag_top_k_results
        
        query_embedding = self.embedding_model.encode([query])[0].tolist()
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
        
        formatted_results = []
        for i in range(len(results["documents"][0])):
            formatted_results.append({
                "content": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "similarity": 1 / (1 + results["distances"][0][i]),  # Convert distance to similarity
                "source": results["metadatas"][0][i].get("source", "unknown")
            })
        
        # Filter by similarity threshold
        return [r for r in formatted_results if r["similarity"] >= settings.rag_similarity_threshold]

    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the knowledge base"""
        return {
            "collection_name": settings.chroma_collection_name,
            "document_count": self.collection.count(),
            "embedding_model": "all-MiniLM-L6-v2",
            "chunk_size": settings.rag_chunk_size
        }