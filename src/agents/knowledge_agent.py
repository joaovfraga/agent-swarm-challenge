from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

from src.agents.base import BaseAgent
from src.agents.prompts import KNOWLEDGE_SYSTEM_PROMPT, RAG_PROMPT_TEMPLATE, WEB_SEARCH_PROMPT_TEMPLATE, WEB_SEARCH_WITH_CONTEXT_TEMPLATE
from src.services.rag_service import RAGService
from src.config.settings import settings

from src.services.web_search_service import WebSearchService

class KnowledgeAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="knowledge_agent",
            name="Knowledge Agent",
            description="Expert in InfinitePay products and general knowledge via RAG and web search",
            temperature=settings.knowledge_agent_temperature
        )
        
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=self.temperature,
            api_key=settings.openai_api_key,
            max_tokens=settings.openai_max_tokens
        )
        
        self.rag_service = RAGService()

        self.web_search_service = WebSearchService()

    def _detect_language(self, message: str) -> str:
        portuguese_indicators = [
        "taxa", "como", "quando", "onde", "que", "da", "do", "para", "não", "é", "em",
        "qual", "quais", "por", "com", "uma", "um", "na", "no", "as", "os",
        "seu", "sua", "meu", "minha", "tem", "ter", "são", "foi", "pode",
        "mais", "muito", "sem", "sobre", "até", "após", "desde", "ainda",
        "também", "apenas", "todos", "todas", "este", "esta", "esse", "essa",
        "último", "última", "hoje", "ontem", "semana", "mês", "ano",
        "presidente", "técnico", "notícias", "jogo", "time", "cidade"
        ]
        
        english_indicators = [
            "what", "how", "when", "where", "the", "of", "for", "fees", "cost", "is", "in",
            "are", "can", "will", "would", "could", "should", "have", "has", "had",
            "with", "without", "from", "to", "at", "on", "by", "about", "through",
            "this", "that", "these", "those", "my", "your", "his", "her", "our",
            "last", "latest", "today", "yesterday", "week", "month", "year",
            "president", "coach", "news", "game", "team", "city", "rates", "fees"
        ]
        
        message_lower = message.lower()
        pt_score = sum(1 for word in portuguese_indicators if word in message_lower)
        en_score = sum(1 for word in english_indicators if word in message_lower)
        
        return "portuguese" if pt_score > en_score else "english"

    async def process(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        self._log_action("Processing knowledge request", {
            "query_type": self._classify_query_type(message),
            "user_id": context.get("user_id")
        })
        
        try:
            is_infinitepay_query = self._is_infinitepay_related(message)
            
            if is_infinitepay_query:
                response_data = await self._handle_infinitepay_query(message, context)
            else:
                response_data = await self._handle_general_query(message, context)
            
            return response_data
            
        except Exception as e:
            self._log_action("Knowledge processing failed", {"error": str(e)})
            return self._create_error_response(message, str(e))

    def _is_infinitepay_related(self, message: str) -> bool:
        infinitepay_keywords = [
            "maquininha", "infinitepay", "infinite", "pay", "smart", "mobile",
            "tap-to-pay", "tap", "pdv", "pix", "conta digital", "conta pj",
            "cartao", "emprestimo", "taxa", "fee", "boleto", "link pagamento",
            "receba na hora", "gestao cobranca", "loja online", "rendimento",
            "rates", "debit", "credit", "débito", "crédito", "card", "cartão",
            "transactions", "transações", "phone", "celular", "machine", "infinitetap", 
            "cashback", "bandeiras", "mastercard", "visa", "elo", "aproximação", 
            "contactless", "nfc", "qr code", "parcelado", "antecipação"
        ]
        
        message_lower = message.lower()
        return any(keyword in message_lower for keyword in infinitepay_keywords)

    async def _handle_infinitepay_query(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        search_results = await self.rag_service.search(message, top_k=5)
        
        if not search_results:
            return {
                "response": "I don't have specific information about that InfinitePay topic. Please contact support for detailed information.",
                "source": "no_rag_results",
                "confidence": 0.2,
                "context_used": []
            }
        
        context_text = self._build_rag_context(search_results)
        response = await self._generate_rag_response(message, context_text)
        
        return {
            "response": response,
            "source": "infinitepay_documentation", 
            "confidence": self._calculate_rag_confidence(search_results),
            "context_used": [r["source"] for r in search_results[:3]]
        }

    async def _handle_general_query(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        if self.web_search_service.is_available():
            # Use real web search
            search_results = await self.web_search_service.search(message, max_results=3)
            web_context = self._build_web_context(search_results)
            response = await self._generate_web_response_with_search(message, web_context)
            
            return {
                "response": f"{response}\n\nNote: This is general information, not related to InfinitePay services.",
                "source": "web_search",
                "confidence": 0.9,
                "context_used": [r["title"] for r in search_results[:2]]
            }
        else:
            # Fallback to LLM general knowledge
            response = await self._generate_web_response(message)
            return {
                "response": f"{response}\n\nNote: This is general information, not related to InfinitePay services.",
                "source": "general_knowledge", 
                "confidence": 0.8,
                "context_used": ["llm_knowledge"]
            }

    def _build_rag_context(self, search_results: List[Dict[str, Any]]) -> str:
        context_parts = []
        for i, result in enumerate(search_results[:3]):
            context_parts.append(f"Source {i+1}: {result['content']}")
        return "\n\n".join(context_parts)

    async def _generate_rag_response(self, query: str, context: str) -> str:
        language = self._detect_language(query)
        language_instruction = "Responda em português." if language == "portuguese" else "Respond in English."
        
        rag_prompt = f"{RAG_PROMPT_TEMPLATE.format(context=context, query=query)}\n\nIMPORTANT: {language_instruction}"
        
        messages = [
            SystemMessage(content=KNOWLEDGE_SYSTEM_PROMPT),
            HumanMessage(content=rag_prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        return response.content

    async def _generate_web_response(self, query: str) -> str:
        language = self._detect_language(query)
        language_instruction = "Responda em português." if language == "portuguese" else "Respond in English."
        
        web_prompt = f"{WEB_SEARCH_PROMPT_TEMPLATE.format(query=query)}\n\nIMPORTANT: {language_instruction}"
        
        messages = [
            SystemMessage(content=KNOWLEDGE_SYSTEM_PROMPT),
            HumanMessage(content=web_prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        return response.content

    def _calculate_rag_confidence(self, search_results: List[Dict[str, Any]]) -> float:
        if not search_results:
            return 0.0
        
        avg_similarity = sum(r["similarity"] for r in search_results[:3]) / min(len(search_results), 3)
        source_bonus = min(len(search_results) * 0.05, 0.15)
        
        return min(avg_similarity + source_bonus, 1.0)

    def _classify_query_type(self, message: str) -> str:
        message_lower = message.lower()
        
        if any(word in message_lower for word in ["taxa", "fee", "custo", "preço"]):
            return "pricing_inquiry"
        elif any(word in message_lower for word in ["como", "how", "funciona"]):
            return "how_to_question"
        else:
            return "general_inquiry"

    def _create_error_response(self, message: str, error: str) -> Dict[str, Any]:
        return {
            "response": "I encountered an issue processing your question. Please try rephrasing or contact support.",
            "source": "error",
            "confidence": 0.0,
            "context_used": [],
            "error": error
        }
    
    def _build_web_context(self, search_results: List[Dict[str, Any]]) -> str:
        context_parts = []
        for i, result in enumerate(search_results[:3]):
            context_parts.append(f"Source {i+1}: {result['content']}")
        return "\n\n".join(context_parts)
    
    async def _generate_web_response_with_search(self, query: str, web_context: str) -> str:
        language = self._detect_language(query)
        language_instruction = "Responda em português." if language == "portuguese" else "Respond in English."
        
        web_prompt = WEB_SEARCH_WITH_CONTEXT_TEMPLATE.format(
            context=web_context, 
            query=query, 
            language_instruction=language_instruction
        )
        
        messages = [
            SystemMessage(content=KNOWLEDGE_SYSTEM_PROMPT),
            HumanMessage(content=web_prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        return response.content
















# from typing import Dict, Any, List, Optional
# from langchain_openai import ChatOpenAI
# from langchain.schema import HumanMessage, SystemMessage

# from src.agents.base import BaseAgent
# from src.agents.prompts import KNOWLEDGE_SYSTEM_PROMPT, RAG_PROMPT_TEMPLATE, WEB_SEARCH_PROMPT_TEMPLATE
# from src.services.rag_service import RAGService
# from src.config.settings import settings


# class KnowledgeAgent(BaseAgent):
#     def __init__(self):
#         super().__init__(
#             agent_id="knowledge_agent",
#             name="Knowledge Agent",
#             description="Expert in InfinitePay products and general knowledge via RAG and web search",
#             temperature=settings.knowledge_agent_temperature
#         )
        
#         self.llm = ChatOpenAI(
#             model=settings.openai_model,
#             temperature=self.temperature,
#             api_key=settings.openai_api_key,
#             max_tokens=settings.openai_max_tokens
#         )
        
#         self.rag_service = RAGService()

#     def _detect_language(self, message: str) -> str:
#         portuguese_indicators = ["taxa", "como", "quando", "onde", "que", "da", "do", "para", "não", "é", "em"]
#         english_indicators = ["what", "how", "when", "where", "the", "of", "for", "fees", "cost", "is", "in"]
        
#         message_lower = message.lower()
#         pt_score = sum(1 for word in portuguese_indicators if word in message_lower)
#         en_score = sum(1 for word in english_indicators if word in message_lower)
        
#         return "portuguese" if pt_score > en_score else "english"

#     async def process(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
#         self._log_action("Processing knowledge request", {
#             "query_type": self._classify_query_type(message),
#             "user_id": context.get("user_id")
#         })
        
#         try:
#             is_infinitepay_query = self._is_infinitepay_related(message)
            
#             if is_infinitepay_query:
#                 response_data = await self._handle_infinitepay_query(message, context)
#             else:
#                 response_data = await self._handle_general_query(message, context)
            
#             return response_data
            
#         except Exception as e:
#             self._log_action("Knowledge processing failed", {"error": str(e)})
#             return self._create_error_response(message, str(e))

#     def _is_infinitepay_related(self, message: str) -> bool:
#         infinitepay_keywords = [
#             "maquininha", "infinitepay", "infinite", "pay", "smart", "mobile",
#             "tap-to-pay", "tap", "pdv", "pix", "conta digital", "conta pj",
#             "cartao", "emprestimo", "taxa", "fee", "boleto", "link pagamento",
#             "receba na hora", "gestao cobranca", "loja online", "rendimento",
#             "rates", "debit", "credit", "débito", "crédito", "card", "cartão",
#             "transactions", "transações", "phone", "celular", "machine", "infinitetap", 
#             "cashback", "bandeiras", "mastercard", "visa", "elo", "aproximação", 
#             "contactless", "nfc", "qr code", "parcelado", "antecipação"
#         ]
        
#         message_lower = message.lower()
#         return any(keyword in message_lower for keyword in infinitepay_keywords)

#     async def _handle_infinitepay_query(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
#         search_results = await self.rag_service.search(message, top_k=5)
        
#         if not search_results:
#             return {
#                 "response": "I don't have specific information about that InfinitePay topic. Please contact support for detailed information.",
#                 "source": "no_rag_results",
#                 "confidence": 0.2,
#                 "context_used": []
#             }
        
#         context_text = self._build_rag_context(search_results)
#         response = await self._generate_rag_response(message, context_text)
        
#         return {
#             "response": response,
#             "source": "infinitepay_documentation", 
#             "confidence": self._calculate_rag_confidence(search_results),
#             "context_used": [r["source"] for r in search_results[:3]]
#         }

#     async def _handle_general_query(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
#         response = await self._generate_web_response(message)
        
#         return {
#             "response": f"{response}\n\nNote: This is general information, not related to InfinitePay services.",
#             "source": "general_knowledge",
#             "confidence": 0.8,
#             "context_used": ["web_knowledge"]
#         }

#     def _build_rag_context(self, search_results: List[Dict[str, Any]]) -> str:
#         context_parts = []
#         for i, result in enumerate(search_results[:3]):
#             context_parts.append(f"Source {i+1}: {result['content']}")
#         return "\n\n".join(context_parts)

#     async def _generate_rag_response(self, query: str, context: str) -> str:
#         language = self._detect_language(query)
#         language_instruction = "Responda em português." if language == "portuguese" else "Respond in English."
        
#         rag_prompt = f"{RAG_PROMPT_TEMPLATE.format(context=context, query=query)}\n\nIMPORTANT: {language_instruction}"
        
#         messages = [
#             SystemMessage(content=KNOWLEDGE_SYSTEM_PROMPT),
#             HumanMessage(content=rag_prompt)
#         ]
        
#         response = await self.llm.ainvoke(messages)
#         return response.content

#     async def _generate_web_response(self, query: str) -> str:
#         language = self._detect_language(query)
#         language_instruction = "Responda em português." if language == "portuguese" else "Respond in English."
        
#         web_prompt = f"{WEB_SEARCH_PROMPT_TEMPLATE.format(query=query)}\n\nIMPORTANT: {language_instruction}"
        
#         messages = [
#             SystemMessage(content=KNOWLEDGE_SYSTEM_PROMPT),
#             HumanMessage(content=web_prompt)
#         ]
        
#         response = await self.llm.ainvoke(messages)
#         return response.content

#     def _calculate_rag_confidence(self, search_results: List[Dict[str, Any]]) -> float:
#         if not search_results:
#             return 0.0
        
#         avg_similarity = sum(r["similarity"] for r in search_results[:3]) / min(len(search_results), 3)
#         source_bonus = min(len(search_results) * 0.05, 0.15)
        
#         return min(avg_similarity + source_bonus, 1.0)

#     def _classify_query_type(self, message: str) -> str:
#         message_lower = message.lower()
        
#         if any(word in message_lower for word in ["taxa", "fee", "custo", "preço"]):
#             return "pricing_inquiry"
#         elif any(word in message_lower for word in ["como", "how", "funciona"]):
#             return "how_to_question"
#         else:
#             return "general_inquiry"

#     def _create_error_response(self, message: str, error: str) -> Dict[str, Any]:
#         return {
#             "response": "I encountered an issue processing your question. Please try rephrasing or contact support.",
#             "source": "error",
#             "confidence": 0.0,
#             "context_used": [],
#             "error": error
#         }