from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

from src.agents.base import BaseAgent
from src.agents.prompts import SUPPORT_SYSTEM_PROMPT
from src.models.database import MockDatabase
from src.config.settings import settings


class SupportAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="support_agent",
            name="Customer Support Agent",
            description="Handles customer account issues with access to customer tools",
            temperature=settings.support_agent_temperature
        )
        
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=self.temperature,
            api_key=settings.openai_api_key,
            max_tokens=settings.openai_max_tokens
        )

    async def process(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        user_id = context.get("user_id", "")
        
        self._log_action("Processing support request", {
            "user_id": user_id,
            "issue_type": self._classify_issue_type(message)
        })
        
        try:
            customer_data = MockDatabase.get_customer(user_id)
            tools_used = ["get_customer_data"]
            
            issue_type = self._classify_issue_type(message)
            
            if issue_type == "login_issue":
                account_status = MockDatabase.get_account_status(user_id)
                tools_used.append("check_account_status")
            elif issue_type == "transaction_issue":
                transactions = MockDatabase.get_transactions(user_id)
                tools_used.append("check_transactions")
            
            support_response = await self._generate_support_response(message, customer_data, issue_type)
            
            return {
                "response": support_response,
                "source": "customer_support",
                "confidence": 0.9,
                "context_used": ["customer_data"],
                "tools_used": tools_used,
                "customer_status": customer_data.get("status", "unknown")
            }
            
        except Exception as e:
            self._log_action("Support processing failed", {"error": str(e)})
            return self._create_error_response(message, str(e))

    async def _generate_support_response(self, message: str, customer_data: Dict, issue_type: str) -> str:
        customer_context = f"""Customer: {customer_data.get('name', 'Unknown')}
Status: {customer_data.get('status', 'unknown')}
Products: {', '.join(customer_data.get('products', []))}
Issue Type: {issue_type}
Message: {message}"""

        messages = [
            SystemMessage(content=SUPPORT_SYSTEM_PROMPT),
            HumanMessage(content=customer_context)
        ]
        
        response = await self.llm.ainvoke(messages)
        return response.content

    def _classify_issue_type(self, message: str) -> str:
        message_lower = message.lower()
        
        if any(word in message_lower for word in ["login", "senha", "password", "acesso"]):
            return "login_issue"
        elif any(word in message_lower for word in ["transação", "transaction", "failed", "falhou"]):
            return "transaction_issue"
        elif any(word in message_lower for word in ["conta", "account", "saldo", "balance"]):
            return "account_issue"
        else:
            return "general_support"

    def _create_error_response(self, message: str, error: str) -> Dict[str, Any]:
        return {
            "response": "Technical difficulties accessing customer systems. Please contact support@infinitepay.io.",
            "source": "error",
            "confidence": 0.0,
            "context_used": [],
            "error": error
        }