from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import time

from src.config.settings import settings


class BaseAgent(ABC):
    def __init__(
        self, 
        agent_id: str, 
        name: str, 
        description: str,
        temperature: float = 0.7
    ):
        self.agent_id = agent_id
        self.name = name
        self.description = description
        self.temperature = temperature
        self.created_at = datetime.now()
    
    @abstractmethod
    async def process(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a message and return response.
        
        Args:
            message: User message to process
            context: Additional context (user_id, previous_messages, etc)
        
        Returns:
            Dict with response, tools_used, processing_time, etc
        """
        pass
    
    async def _measure_processing_time(self, func, *args, **kwargs):
        """Measure processing time of a function"""
        start_time = time.time()
        result = await func(*args, **kwargs)
        processing_time = time.time() - start_time
        return result, processing_time
    
    def _log_action(self, action: str, details: Dict[str, Any] = None):
        """Log agent action"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent_id": self.agent_id,
            "action": action,
            "details": details or {}
        }
        # For now, just print. Later we can use proper logging
        if settings.debug:
            print(f"[{self.name}] {action}: {details}")
    
    def get_info(self) -> Dict[str, Any]:
        """Get agent information"""
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "description": self.description,
            "temperature": self.temperature,
            "created_at": self.created_at.isoformat()
        }