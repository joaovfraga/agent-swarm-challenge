from typing import Dict, Any
import json
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

from src.agents.base import BaseAgent
from src.agents.prompts import ESCALATION_SYSTEM_PROMPT
from src.models.database import MockDatabase
from src.config.settings import settings


class EscalationAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="escalation_agent",
            name="Escalation Agent",
            description="Analyzes interactions for human escalation needs",
            temperature=0.3
        )
        
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=self.temperature,
            api_key=settings.openai_api_key,
            max_tokens=500
        )
    
    async def process(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Required by BaseAgent - not used in normal flow"""
        return {
            "response": "Escalation Agent is for post-processing analysis only",
            "source": "escalation_direct",
            "confidence": 0.0,
            "context_used": []
        }

    async def analyze_post_processing(self, original_message: str, agent_response: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze completed interaction for escalation needs"""
        
        # Quick rules-based check first
        if self._quick_escalation_check(original_message, agent_response):
            return self._create_escalation_response(original_message, agent_response, context, "automatic")
        
        # LLM analysis for complex cases
        try:
            llm_analysis = await self._llm_escalation_analysis(original_message, agent_response, context)
            
            if llm_analysis.get("should_escalate", False):
                return self._create_escalation_response(
                    original_message, agent_response, context, 
                    "llm", llm_analysis
                )
        except Exception as e:
            self._log_action("LLM escalation analysis failed", {"error": str(e)})
        
        return {"should_escalate": False, "original_response": agent_response}

    def _quick_escalation_check(self, message: str, response: Dict[str, Any]) -> bool:
        """Fast rules-based escalation detection"""
        confidence = response.get("confidence", 1.0)
        message_lower = message.lower()
        
        # Low confidence threshold
        if confidence < 0.3:
            return True
        
        # Critical keywords
        critical_keywords = [
            "hackeada", "hacked", "fraude", "fraud", "urgente", "urgent",
            "bloqueada", "locked", "não consigo", "can't access"
        ]
        
        return any(keyword in message_lower for keyword in critical_keywords)

    async def _llm_escalation_analysis(self, message: str, response: Dict, context: Dict) -> Dict[str, Any]:
        """Use LLM for sophisticated escalation analysis"""
        
        analysis_prompt = f"""ORIGINAL USER MESSAGE: {message}

AGENT RESPONSE SUMMARY:
- Agent: {response.get('source', 'unknown')}
- Confidence: {response.get('confidence', 'unknown')}
- Response: {response.get('message', '')[:200]}...

USER CONTEXT:
- User ID: {context.get('user_id', 'unknown')}

Analyze if this interaction requires human escalation based on the criteria provided."""

        messages = [
            SystemMessage(content=ESCALATION_SYSTEM_PROMPT),
            HumanMessage(content=analysis_prompt)
        ]
        
        llm_response = await self.llm.ainvoke(messages)
        
        try:
            return json.loads(llm_response.content)
        except json.JSONDecodeError:
            import re
            json_match = re.search(r'\{.*\}', llm_response.content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return {"should_escalate": False}

    def _create_escalation_response(self, message: str, response: Dict, context: Dict, escalation_type: str, llm_data: Dict = None) -> Dict[str, Any]:
        """Create escalation response with ticket"""
        
        priority = "high" if escalation_type == "automatic" else llm_data.get("priority", "medium")
        
        ticket = MockDatabase.create_support_ticket(
            user_id=context.get("user_id", "unknown"),
            issue_description=message,
            priority=priority
        )
        
        escalation_message = (
            llm_data.get("suggested_response", "") if llm_data 
            else f"I understand this is important to you. I've created ticket {ticket['ticket_id']} for specialized assistance."
        )
        
        return {
            "should_escalate": True,
            "escalation_type": escalation_type,
            "enhanced_response": {
                **response,
                "message": f"{response['message']}\n\n{escalation_message}",
                "escalated_to_human": True,
                "ticket_id": ticket["ticket_id"],
                "escalation_priority": priority
            }
        }