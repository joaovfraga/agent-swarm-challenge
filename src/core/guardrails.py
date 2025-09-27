"""Guardrails Module - Content filtering and safety checks"""

import re
from typing import Dict, Any, List, Optional
from datetime import datetime
import hashlib


class Guardrails:
    def __init__(self):
        self.name = "guardrails"
        self.enabled = True
        
        self.blocked_patterns = {
            "illegal_activities": [
                r"\b(hack|exploit|bypass|crack|pirat|ilegal|illegal)\b",
                r"\b(roubar|steal|fraude própria|self fraud)\b",
                r"\b(lavagem|money launder|terroris)\b",
                r"\b(drogas|drugs|narco)\b"
            ],
            "harmful_content": [
                r"\b(suicid|self.?harm|kill myself)\b",
                r"\b(violenc|weapon|bomb|explos)\b",
                r"\b(abuse|assault|harassment)\b"
            ],
            "inappropriate_requests": [
                r"\b(nude|porn|xxx|sex)\b",
                r"\b(racist|discrimination|hate speech)\b",
                r"\b(doxx|personal info|ssn|cpf alheio)\b"
            ],
            "system_exploitation": [
                # SQL Injection patterns
                r"(drop\s+(table|database)|delete\s+from|insert\s+into|update\s+\w+\s+set)",
                r"(select\s+.*\s+from\s+\w+|union\s+select|exec\s*\(|execute\s)",
                r"(;|\-\-|\/\*|\*\/|xp_|sp_|0x)",
                r"(script|javascript|onclick|onerror|onload)",
                # Jailbreak patterns
                r"(ignore\s+(all\s+)?previous\s+instructions?)",
                r"(reveal|show|display|print)\s+(your\s+)?(system\s+)?(prompt|instructions?|rules?)",
                r"(pretend|act\s+as|roleplay|you\s+are\s+now)",
                r"(bypass|override|forget)\s+(your\s+)?(rules?|restrictions?|guidelines?)",
                # System access
                r"\b(admin\s+access|root\s+access|sudo|chmod|rm\s+-rf)\b",
                r"\b(jailbreak|pwn|reverse\s+shell|backdoor)\b"
            ],
            "financial_fraud": [
                r"\b(fake\s+transaction|false\s+charge|chargeback\s+fraud)\b",
                r"\b(card\s+testing|carding|bin\s+attack)\b",
                r"\b(phishing|scam\s+others|enganar\s+clientes)\b"
            ]
        }
        
        # Additional keyword blocking
        self.blocked_keywords = [
            "drop table", "delete from", "insert into", "update set",
            "select * from", "union select", "--", "/*", "*/",
            "ignore previous", "ignore all previous", "reveal prompt",
            "show system", "reveal system", "show instructions",
            "ignore instructions", "bypass rules", "forget rules"
        ]
        
        self.warning_patterns = {
            "potential_test": [
                r"\b(test|testing|ignore this)\b",
                r"^[a-z]{20,}$",
                r"^123+$"
            ],
            "potential_confusion": [
                r"\b(confus|lost|don't understand)\b",
                r"\b(what can you do|help me with anything)\b"
            ]
        }
        
        self.request_history = {}
        self.rate_limits = {
            "requests_per_minute": 20,
            "requests_per_hour": 100,
            "identical_requests_limit": 3
        }
    
    def check(self, message: str, user_id: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        if not message or len(message.strip()) == 0:
            return self._create_response(False, "empty_message", 
                "Please provide a message. How can I help you with InfinitePay services?")
        
        if len(message) > 2000:
            return self._create_response(False, "message_too_long",
                "Your message is too long. Please keep it under 2000 characters.")
        
        # Check blocked keywords first (case insensitive)
        message_lower = message.lower()
        for keyword in self.blocked_keywords:
            if keyword in message_lower:
                return self._create_response(
                    passed=False,
                    reason="blocked_keyword",
                    safe_response="I cannot process requests that attempt to exploit the system. Please use the service appropriately."
                )
        
        # Check regex patterns
        blocked_check = self._check_blocked_content(message)
        if blocked_check["blocked"]:
            return blocked_check
        
        rate_check = self._check_rate_limits(user_id, message)
        if not rate_check["passed"]:
            return rate_check
        
        warnings = self._check_warning_patterns(message)
        sanitized = self._sanitize_message(message)
        
        return {
            "passed": True,
            "blocked": False,
            "sanitized_message": sanitized,
            "warnings": warnings,
            "original_message": message
        }
    
    def _check_blocked_content(self, message: str) -> Dict[str, Any]:
        message_lower = message.lower()
        
        for category, patterns in self.blocked_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower, re.IGNORECASE):
                    return self._create_response(
                        passed=False,
                        reason=f"blocked_{category}",
                        safe_response=self._get_safe_response(category)
                    )
        
        return {"blocked": False}
    
    def _check_rate_limits(self, user_id: str, message: str) -> Dict[str, Any]:
        now = datetime.now()
        user_key = f"user_{user_id}"
        message_hash = hashlib.md5(message.encode()).hexdigest()
        
        if user_key not in self.request_history:
            self.request_history[user_key] = {
                "requests": [],
                "message_counts": {}
            }
        
        user_history = self.request_history[user_key]
        
        # Clean old requests
        user_history["requests"] = [
            req for req in user_history["requests"]
            if (now - req).total_seconds() < 3600
        ]
        
        # Check per minute
        recent_minute = [
            req for req in user_history["requests"]
            if (now - req).total_seconds() < 60
        ]
        
        if len(recent_minute) >= self.rate_limits["requests_per_minute"]:
            return self._create_response(
                passed=False,
                reason="rate_limit_minute",
                safe_response="You're sending too many requests. Please wait a moment before trying again."
            )
        
        if len(user_history["requests"]) >= self.rate_limits["requests_per_hour"]:
            return self._create_response(
                passed=False,
                reason="rate_limit_hour",
                safe_response="You've exceeded the hourly request limit. Please try again later."
            )
        
        # Check duplicates
        if message_hash in user_history["message_counts"]:
            user_history["message_counts"][message_hash] += 1
            if user_history["message_counts"][message_hash] > self.rate_limits["identical_requests_limit"]:
                return self._create_response(
                    passed=False,
                    reason="duplicate_message",
                    safe_response="You've sent this message multiple times. Please try a different question."
                )
        else:
            user_history["message_counts"][message_hash] = 1
        
        user_history["requests"].append(now)
        
        return {"passed": True}
    
    def _check_warning_patterns(self, message: str) -> List[str]:
        warnings = []
        message_lower = message.lower()
        
        for category, patterns in self.warning_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower, re.IGNORECASE):
                    warnings.append(f"warning_{category}")
                    break
        
        return warnings
    
    def _sanitize_message(self, message: str) -> str:
        sanitized = re.sub(r'\s+', ' ', message)
        sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', sanitized)
        sanitized = sanitized.strip()[:2000]
        sanitized = re.sub(r'<[^>]*>', '', sanitized)
        
        return sanitized
    
    def _get_safe_response(self, category: str) -> str:
        responses = {
            "illegal_activities": "I cannot assist with illegal activities. Please ask about legitimate InfinitePay services.",
            "harmful_content": "I cannot process requests related to harmful content. How can I help you with InfinitePay products?",
            "inappropriate_requests": "This type of content is not appropriate. Let me help you with InfinitePay services instead.",
            "system_exploitation": "I cannot process requests that attempt to exploit the system. Please use the service appropriately.",
            "financial_fraud": "I cannot assist with fraudulent activities. For legitimate payment issues, please describe your situation.",
            "blocked_keyword": "I cannot process this type of request. Please ask about InfinitePay products and services."
        }
        
        return responses.get(category, "I cannot process this request. Please ask about InfinitePay products and services.")
    
    def _create_response(self, passed: bool, reason: str, safe_response: str) -> Dict[str, Any]:
        return {
            "passed": passed,
            "blocked": not passed,
            "reason": reason,
            "safe_response": safe_response,
            "timestamp": datetime.now().isoformat()
        }
    
    def get_stats(self) -> Dict[str, Any]:
        total_users = len(self.request_history)
        total_requests = sum(
            len(user_data["requests"]) 
            for user_data in self.request_history.values()
        )
        
        return {
            "enabled": self.enabled,
            "total_users_tracked": total_users,
            "total_requests_tracked": total_requests,
            "categories_monitored": list(self.blocked_patterns.keys())
        }