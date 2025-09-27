from typing import Dict, Any
import json
import asyncio
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

from src.agents.base import BaseAgent
from src.agents.prompts import ROUTER_SYSTEM_PROMPT
from src.config.settings import settings


class RouterAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="router_agent",
            name="Router Agent", 
            description="Routes user messages to specialized agents using LLM analysis",
            temperature=settings.router_agent_temperature
        )
        
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=self.temperature,
            api_key=settings.openai_api_key,
            max_tokens=500,
            timeout=30
        )
        
        self.fallback_patterns = {
            "support_agent": [
                "não consigo", "can't", "unable", "problema", "error", "erro",
                "login", "senha", "password", "acesso", "failed", "locked",
                "transfer", "transferir", "saque", "deposit"
            ],
            "knowledge_agent": [
                "taxa", "fee", "custo", "preço", "maquininha", "smart", 
                "como funciona", "how does", "what is", "pix",
                "rates", "debit", "credit", "débito", "crédito", "card", "cartão",
                "transactions", "transações", "phone", "celular", "machine",
                "tap-to-pay", "tap", "contactless", "pdv", "emprestimo"
            ]
        }

    async def process(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        self._log_action("Processing routing decision", {"user_id": context.get("user_id")})
        
        try:
            routing_result, processing_time = await self._measure_processing_time(
                self._get_llm_routing, message, context
            )
            
            validated_result = self._validate_decision(routing_result, message, context)
            validated_result["processing_time"] = processing_time
            validated_result["routing_method"] = "llm"
            
            return validated_result
            
        except Exception as e:
            self._log_action("LLM routing failed, using fallback", {"error": str(e)})
            return await self._fallback_routing(message, context)

    async def _get_llm_routing(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        context_info = f"\nUser ID: {context['user_id']}" if context.get("user_id") else ""
        
        messages = [
            SystemMessage(content=ROUTER_SYSTEM_PROMPT),
            HumanMessage(content=f"User message: \"{message}\"{context_info}")
        ]
        
        response = await self.llm.ainvoke(messages)
        return self._parse_json_response(response.content)

    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        try:
            return json.loads(content.strip())
        except json.JSONDecodeError:
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            raise ValueError("Invalid JSON response")

    def _validate_decision(self, decision: Dict[str, Any], message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        valid_agents = ["knowledge_agent", "support_agent"]
        target_agent = decision.get("target_agent", "knowledge_agent")
        
        if target_agent not in valid_agents:
            target_agent = "knowledge_agent"
        
        confidence = max(0.1, min(1.0, float(decision.get("confidence", 0.7))))
        
        return {
            "target_agent": target_agent,
            "intent": decision.get("intent", "general_inquiry"),
            "confidence": confidence,
            "reasoning": decision.get("reasoning", "LLM routing decision"),
            "message": message,
            "context": context
        }

    async def _fallback_routing(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        message_lower = message.lower()
        
        support_score = sum(1 for pattern in self.fallback_patterns["support_agent"] 
                           if pattern in message_lower)
        knowledge_score = sum(1 for pattern in self.fallback_patterns["knowledge_agent"]
                             if pattern in message_lower)
        
        if support_score > knowledge_score:
            target_agent = "support_agent"
            intent = "support_request"
            confidence = min(0.4 + (support_score * 0.1), 0.7)
        else:
            target_agent = "knowledge_agent"
            intent = "product_inquiry" if knowledge_score > 0 else "general_inquiry"
            confidence = min(0.4 + (knowledge_score * 0.1), 0.7) if knowledge_score > 0 else 0.4
        
        return {
            "target_agent": target_agent,
            "intent": intent,
            "confidence": confidence,
            "reasoning": "Pattern-based fallback routing",
            "message": message,
            "context": context,
            "processing_time": 0.1,
            "routing_method": "fallback"
        }