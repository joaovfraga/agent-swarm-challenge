from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from src.config.settings import settings
from src.models.schemas import ChatRequest, ChatResponse, HealthResponse
from src.core.orchestrator import SwarmOrchestrator

# Global orchestrator instance
orchestrator = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global orchestrator
    print(f"Starting {settings.app_name}")
    print(f"Environment: {settings.environment}")
    print(f"Debug mode: {settings.debug}")
    
    # Initialize orchestrator
    orchestrator = SwarmOrchestrator()
    print("Agent Swarm initialized")
    
    yield
    
    print("Shutting down application")


app = FastAPI(
    title=settings.app_name,
    description="Multi-agent system for InfinitePay customer support",
    version="1.0.0",
    debug=settings.debug,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "message": "Agent Swarm API is running",
        "app_name": settings.app_name,
        "environment": settings.environment
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        app_name=settings.app_name,
        version="1.0.0"
    )


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    return await orchestrator.process_message(request.message, request.user_id)


@app.get("/status")
async def system_status():
    return orchestrator.get_system_status()


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )