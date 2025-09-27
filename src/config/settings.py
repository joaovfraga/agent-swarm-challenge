from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional, List
import os


class Settings(BaseSettings):
    # Application
    app_name: str = "Agent Swarm InfinitePay"
    debug: bool = Field(default=False, description="Debug mode")
    environment: str = Field(default="development", description="Environment")
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    
    # OpenAI Configuration
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_model: str = Field(default="gpt-4o-mini", description="OpenAI model")
    openai_temperature: float = Field(default=0.7, description="OpenAI temperature")
    openai_max_tokens: int = Field(default=2000, description="OpenAI max tokens")
    
    # Embedding Configuration
    embedding_model: str = Field(default="text-embedding-3-small", description="Embedding model")
    embedding_dimensions: int = Field(default=1536, description="Embedding dimensions")
    
    # ChromaDB Configuration
    chroma_db_path: str = Field(default="./data/vectordb", description="ChromaDB path")
    chroma_collection_name: str = Field(default="infinitepay_knowledge", description="ChromaDB collection")
    
    # RAG Configuration
    rag_chunk_size: int = Field(default=1000, description="RAG chunk size")
    rag_chunk_overlap: int = Field(default=200, description="RAG chunk overlap")
    rag_top_k_results: int = Field(default=5, description="RAG top K results")
    rag_similarity_threshold: float = Field(default=0.3, description="RAG similarity threshold")
    
    # Agent Configuration
    router_agent_temperature: float = Field(default=0.3, description="Router agent temperature")
    knowledge_agent_temperature: float = Field(default=0.7, description="Knowledge agent temperature")
    support_agent_temperature: float = Field(default=0.5, description="Support agent temperature")
    
    # Web Search Configuration
    web_search_api_key: Optional[str] = Field(default=None, description="Web search API key")
    web_search_provider: str = Field(default="tavily", description="Web search provider")
    
    # Cache Configuration
    enable_cache: bool = Field(default=True, description="Enable caching")
    cache_ttl: int = Field(default=3600, description="Cache TTL in seconds")
    
    # Scraping Configuration
    scraping_delay: int = Field(default=1, description="Scraping delay in seconds")
    scraping_timeout: int = Field(default=30, description="Scraping timeout")
    user_agent: str = Field(
        default="Mozilla/5.0 (compatible; InfinitePayBot/1.0)", 
        description="User agent for scraping"
    )
    
    # CORS Configuration
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"], 
        description="CORS origins"
    )
    allowed_hosts: List[str] = Field(
        default=["localhost", "127.0.0.1"], 
        description="Allowed hosts"
    )
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()