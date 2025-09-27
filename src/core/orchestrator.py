from typing import Dict, Any, List
import asyncio
import time

from src.agents.router_agent import RouterAgent
from src.agents.knowledge_agent import KnowledgeAgent
from src.agents.support_agent import SupportAgent
from src.core.guardrails import Guardrails
from src.models.schemas import ChatResponse, AgentAction


class SwarmOrchestrator:
    def __init__(self):
        self.router_agent = RouterAgent()
        self.knowledge_agent = KnowledgeAgent()
        self.support_agent = SupportAgent()

        self.guardrails = Guardrails()
        
        self.agents = {
            "router_agent": self.router_agent,
            "knowledge_agent": self.knowledge_agent,
            "support_agent": self.support_agent
        }

    async def process_message(self, message: str, user_id: str) -> ChatResponse:
        start_time = time.time()
        workflow = []
        context = {"user_id": user_id}
        
        try:

            guardrails_result = self.guardrails.check(message, user_id, context)
            
            if not guardrails_result["passed"]:
                return ChatResponse(
                    success=True,
                    message=guardrails_result["safe_response"],
                    user_id=user_id,
                    agents_involved=["guardrails"],
                    workflow=[AgentAction(
                        agent_name="guardrails",
                        action=f"Blocked: {guardrails_result['reason']}",
                        tool_calls={},
                        processing_time=0.01
                    )],
                    total_processing_time=time.time() - start_time,
                    confidence=1.0,
                    metadata={
                        "guardrails_blocked": True,
                        "block_reason": guardrails_result["reason"]
                    }
                )

            message = guardrails_result.get("sanitized_message", message)
            

            if guardrails_result.get("warnings"):
                workflow.append(AgentAction(
                    agent_name="guardrails",
                    action=f"Warnings: {', '.join(guardrails_result['warnings'])}",
                    tool_calls={},
                    processing_time=0.01
                ))

            # Step 1: Route the message
            routing_result = await self.router_agent.process(message, context)
            
            workflow.append(AgentAction(
                agent_name="router_agent",
                action=f"Routed to {routing_result['target_agent']}",
                tool_calls={"intent": routing_result["intent"]},
                processing_time=routing_result.get("processing_time", 0.1)
            ))
            
            # Step 2: Process with target agent
            target_agent_name = routing_result["target_agent"]
            target_agent = self.agents[target_agent_name]
            
            agent_result = await target_agent.process(message, context)
            
            workflow.append(AgentAction(
                agent_name=target_agent_name,
                action="Generated response",
                tool_calls={"tools_used": agent_result.get("tools_used", [])},
                processing_time=agent_result.get("processing_time", 0.1)
            ))
            
            total_time = time.time() - start_time
            
            return ChatResponse(
                success=True,
                message=agent_result["response"],
                user_id=user_id,
                agents_involved=[a.agent_name for a in workflow],
                workflow=workflow,
                total_processing_time=total_time,
                confidence=agent_result.get("confidence", 0.8),
                metadata={
                    "source": agent_result.get("source", "unknown"),
                    "context_used": agent_result.get("context_used", []),
                    "routing_confidence": routing_result.get("confidence", 0.8)
                }
            )
            
        except Exception as e:
            return ChatResponse(
                success=False,
                message="I encountered an error processing your request. Please try again.",
                user_id=user_id,
                agents_involved=["orchestrator"],
                workflow=workflow,
                total_processing_time=time.time() - start_time,
                confidence=0.0,
                metadata={"error": str(e)}
            )

    def get_system_status(self) -> Dict[str, Any]:
        return {
            "agents_loaded": list(self.agents.keys()),
            "router_status": "active",
            "knowledge_agent_status": "active", 
            "support_agent_status": "active",
            "guardrails_status": "active", 
            "total_agents": len(self.agents)
        }