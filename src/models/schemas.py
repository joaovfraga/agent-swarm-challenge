from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime


class ChatRequest(BaseModel):
    message: str = Field(..., description="User message", min_length=1, max_length=1000)
    user_id: str = Field(..., description="User identifier", min_length=1, max_length=100)


class AgentAction(BaseModel):
    agent_name: str = Field(..., description="Name of the agent")
    action: str = Field(..., description="Action performed by agent")
    tool_calls: Dict[str, Any] = Field(default_factory=dict, description="Tools called by agent")
    processing_time: float = Field(..., description="Processing time in seconds")


class ChatResponse(BaseModel):
    success: bool = Field(..., description="Whether the request was successful")
    message: str = Field(..., description="Final response message")
    user_id: str = Field(..., description="User identifier")
    agents_involved: List[str] = Field(..., description="List of agents that processed the request")
    workflow: List[AgentAction] = Field(..., description="Detailed workflow of agent actions")
    total_processing_time: float = Field(..., description="Total processing time")
    confidence: float = Field(..., description="Confidence score of the response")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")


class HealthResponse(BaseModel):
    status: str = Field(..., description="Health status")
    app_name: str = Field(..., description="Application name")
    version: str = Field(..., description="Application version")
    timestamp: datetime = Field(default_factory=datetime.now, description="Current timestamp")


class ErrorResponse(BaseModel):
    success: bool = Field(default=False, description="Success status")
    error: str = Field(..., description="Error message")
    error_code: str = Field(..., description="Error code")
    timestamp: datetime = Field(default_factory=datetime.now, description="Error timestamp")