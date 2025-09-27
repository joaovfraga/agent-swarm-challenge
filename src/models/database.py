from typing import Dict, Any, List
from datetime import datetime, timedelta
import random

# Mock customer database
MOCK_CUSTOMERS = {
    "client789": {
        "name": "João Silva",
        "email": "joao.silva@email.com",
        "phone": "+55 11 99999-9999",
        "status": "active",
        "account_type": "premium",
        "registration_date": "2023-05-15",
        "last_login": "2024-09-20T10:30:00",
        "products": ["maquininha_smart", "conta_digital", "pix"],
        "recent_transactions": 15,
        "total_volume": "R$ 45.230,50",
        "issues_count": 0,
        "address": "São Paulo, SP"
    },
    "user123": {
        "name": "Maria Santos",
        "email": "maria.santos@email.com", 
        "phone": "+55 11 88888-8888",
        "status": "active",
        "account_type": "basic",
        "registration_date": "2024-01-10",
        "last_login": "2024-09-23T15:20:00",
        "products": ["tap_to_pay"],
        "recent_transactions": 8,
        "total_volume": "R$ 12.450,00",
        "issues_count": 1,
        "address": "Rio de Janeiro, RJ"
    },
    "empresa456": {
        "name": "Loja ABC Ltda",
        "email": "contato@lojaabc.com.br",
        "phone": "+55 11 77777-7777",
        "status": "active",
        "account_type": "business",
        "registration_date": "2022-11-20",
        "last_login": "2024-09-24T09:15:00",
        "products": ["maquininha_smart", "pdv", "conta_pj", "link_pagamento"],
        "recent_transactions": 156,
        "total_volume": "R$ 234.567,80",
        "issues_count": 2,
        "address": "Belo Horizonte, MG"
    },
    "startup999": {
        "name": "TechStart Innovations",
        "email": "admin@techstart.com.br",
        "phone": "+55 11 66666-6666", 
        "status": "pending_verification",
        "account_type": "startup",
        "registration_date": "2024-09-01",
        "last_login": "2024-09-23T20:45:00",
        "products": ["tap_to_pay", "loja_online"],
        "recent_transactions": 3,
        "total_volume": "R$ 1.250,00",
        "issues_count": 0,
        "address": "Florianópolis, SC"
    },
    "inativo111": {
        "name": "Carlos Oliveira",
        "email": "carlos@email.com",
        "phone": "+55 11 55555-5555",
        "status": "inactive",
        "account_type": "basic",
        "registration_date": "2023-08-10",
        "last_login": "2024-07-15T14:20:00",
        "products": ["maquininha_mobile"],
        "recent_transactions": 0,
        "total_volume": "R$ 8.900,00",
        "issues_count": 3,
        "address": "Salvador, BA"
    }
}

# Mock account status data
MOCK_ACCOUNT_STATUS = {
    "client789": {
        "account_locked": False,
        "password_reset_needed": False,
        "two_factor_enabled": True,
        "last_failed_login": None,
        "security_alerts": [],
        "verification_status": "verified"
    },
    "user123": {
        "account_locked": False,
        "password_reset_needed": True,
        "two_factor_enabled": False,
        "last_failed_login": "2024-09-22T08:15:00",
        "security_alerts": ["Multiple failed login attempts"],
        "verification_status": "verified"
    },
    "empresa456": {
        "account_locked": False,
        "password_reset_needed": False,
        "two_factor_enabled": True,
        "last_failed_login": None,
        "security_alerts": [],
        "verification_status": "verified"
    },
    "startup999": {
        "account_locked": False,
        "password_reset_needed": False,
        "two_factor_enabled": False,
        "last_failed_login": None,
        "security_alerts": ["Pending document verification"],
        "verification_status": "pending"
    },
    "inativo111": {
        "account_locked": True,
        "password_reset_needed": True,
        "two_factor_enabled": False,
        "last_failed_login": "2024-09-10T12:00:00",
        "security_alerts": ["Account suspended due to inactivity"],
        "verification_status": "verified"
    }
}

# Mock transaction data
MOCK_TRANSACTIONS = {
    "client789": [
        {"id": "tx_001", "amount": "R$ 150,00", "status": "completed", "date": "2024-09-23T14:30:00", "type": "card_payment"},
        {"id": "tx_002", "amount": "R$ 89,50", "status": "completed", "date": "2024-09-22T16:45:00", "type": "pix"},
        {"id": "tx_003", "amount": "R$ 230,00", "status": "completed", "date": "2024-09-21T11:20:00", "type": "card_payment"}
    ],
    "user123": [
        {"id": "tx_004", "amount": "R$ 45,00", "status": "failed", "date": "2024-09-23T10:15:00", "type": "tap_to_pay"},
        {"id": "tx_005", "amount": "R$ 120,00", "status": "completed", "date": "2024-09-21T13:30:00", "type": "tap_to_pay"}
    ],
    "empresa456": [
        {"id": "tx_006", "amount": "R$ 1.250,00", "status": "completed", "date": "2024-09-24T09:00:00", "type": "card_payment"},
        {"id": "tx_007", "amount": "R$ 890,00", "status": "pending", "date": "2024-09-24T08:45:00", "type": "pix"},
        {"id": "tx_008", "amount": "R$ 560,00", "status": "completed", "date": "2024-09-23T17:20:00", "type": "link_payment"}
    ]
}


class MockDatabase:
    """Mock database interface for customer support operations"""
    
    @staticmethod
    def get_customer(user_id: str) -> Dict[str, Any]:
        return MOCK_CUSTOMERS.get(user_id, {})
    
    @staticmethod 
    def get_account_status(user_id: str) -> Dict[str, Any]:
        return MOCK_ACCOUNT_STATUS.get(user_id, {})
    
    @staticmethod
    def get_transactions(user_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        return MOCK_TRANSACTIONS.get(user_id, [])[:limit]
    
    @staticmethod
    def create_support_ticket(user_id: str, issue_description: str, priority: str = "medium") -> Dict[str, Any]:
        ticket_id = f"TICK_{random.randint(10000, 99999)}"
        return {
            "ticket_id": ticket_id,
            "user_id": user_id,
            "description": issue_description,
            "priority": priority,
            "status": "open",
            "created_at": datetime.now().isoformat(),
            "assigned_to": "support_team"
        }