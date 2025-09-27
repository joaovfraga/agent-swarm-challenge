# Agent Swarm InfinitePay - Multi-Agent Customer Support System

A sophisticated multi-agent system designed to handle customer inquiries about InfinitePay's products and services using RAG (Retrieval-Augmented Generation) technology and intelligent agent orchestration.

## 🚀 Quick Start

```bash
# Clone the repository
git clone <repository-url>
cd agent-swarm

# Setup environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env and add your OpenAI API key

# Setup knowledge base
python scripts/setup_rag.py

# Run the application
python -m src.main
```

The API will be available at `http://localhost:8000`

## 🏗️ Architecture Overview

### Agent Swarm Design

The system implements a sophisticated multi-agent architecture with intelligent routing and safety measures:

```
User Request → Guardrails → Router Agent → [Knowledge/Support Agent] → Response
                   ↓                              ↓
              (Blocked)                   (Escalation Agent)
                                                  ↓
                                           (Human Handoff)
```

### Core Agents

#### 1. Router Agent
- **Purpose**: Entry point and intelligent request classification
- **Technology**: GPT-4o-mini with custom prompting
- **Capabilities**:
  - Analyzes user intent using LLM-based classification
  - Routes to appropriate specialist agent
  - Maintains conversation context
  - Fallback routing for edge cases (defaults to Knowledge Agent with 0.4 confidence)

#### 2. Knowledge Agent
- **Purpose**: Information retrieval and question answering
- **Technology**: RAG with ChromaDB + Tavily Web Search
- **Capabilities**:
  - Searches InfinitePay documentation (18 pages indexed)
  - Falls back to web search for current events using Tavily API
  - Confidence scoring for answer quality
  - Source attribution for transparency

#### 3. Customer Support Agent
- **Purpose**: Account and transaction assistance
- **Technology**: Mock database with realistic customer data
- **Tools**:
  - `get_customer_data`: Retrieves customer profile information
  - `check_account_status`: Verifies account security and status
  - `check_transactions`: Lists recent transaction history

### Bonus Features

#### Guardrails System ✅
- Content filtering for inappropriate requests
- SQL injection and jailbreak protection
- Rate limiting (20 req/min, 100 req/hour)
- Duplicate request detection
- Input sanitization
- Blocks harmful keywords and patterns

#### Escalation Agent 🔧
- Code implemented but not integrated in main flow
- Detects low-confidence responses (<0.4)
- Identifies user frustration keywords
- Creates support tickets
- Priority-based routing (low/medium/high/urgent)

## 📊 RAG Pipeline

### Data Ingestion
1. **Web Scraping**: BeautifulSoup4 extracts content from 18 InfinitePay pages
2. **Text Processing**: Content cleaned and structured into JSON
3. **Embedding**: Sentence-transformers (all-MiniLM-L6-v2) for semantic search
4. **Storage**: ChromaDB for persistent vector storage

### Retrieval Strategy
```
Query → Embedding → Semantic Search → Top-K Results → LLM Context → Response
```

- **Similarity Threshold**: 0.3 for relevance filtering
- **Context Window**: Top 5 most relevant chunks
- **Fallback**: Tavily web search for out-of-domain queries

### Indexed Pages
- Payment solutions (Maquininha, Tap to Pay, PDV)
- Financial services (Conta Digital, PIX, Empréstimo)
- Management tools (Gestão de Cobrança, Link de Pagamento)
- E-commerce (Loja Online, Boleto)

## 🧪 Test Users Available

The system includes 5 pre-configured test users with different profiles:

### Active Premium User
- **User ID**: `client789`
- **Name**: João Silva
- **Products**: Maquininha Smart, Conta Digital, PIX
- **Status**: Active, verified, two-factor enabled
- **Use case**: Test successful account queries and transactions

### Basic User with Issues
- **User ID**: `user123`
- **Name**: Maria Santos  
- **Products**: Tap to Pay
- **Status**: Active, password reset needed
- **Use case**: Test security alerts and failed login attempts

### Business Account
- **User ID**: `empresa456`
- **Name**: Loja ABC Ltda
- **Products**: Full suite (Maquininha, PDV, Conta PJ, Link)
- **Status**: Active business account
- **Use case**: Test business features and high-volume transactions

### Pending Verification
- **User ID**: `startup999`
- **Name**: TechStart Innovations
- **Status**: Pending document verification
- **Use case**: Test restricted account scenarios

### Inactive Account
- **User ID**: `inativo111`
- **Name**: Carlos Oliveira
- **Status**: Account locked due to inactivity
- **Use case**: Test blocked account handling and security alerts

## 🔧 API Reference

### POST /chat
Process user messages through the agent swarm.

**Request:**
```json
{
  "message": "What are the fees for Maquininha Smart?",
  "user_id": "client789"
}
```

**Response:**
```json
{
  "success": true,
  "message": "The Maquininha Smart offers competitive rates...",
  "user_id": "client789",
  "agents_involved": ["router_agent", "knowledge_agent"],
  "workflow": [
    {
      "agent_name": "router_agent",
      "action": "Routed to knowledge_agent",
      "processing_time": 0.15
    },
    {
      "agent_name": "knowledge_agent",
      "action": "Generated response",
      "processing_time": 1.2
    }
  ],
  "confidence": 0.85,
  "metadata": {
    "source": "infinitepay_documentation",
    "context_used": ["maquininha_smart", "fees"]
  }
}
```

### GET /
Health check endpoint.

### GET /status
System status and loaded agents.

## 💡 Example Use Cases

### Product Information
```json
{
  "message": "What are the fees for Maquininha Smart?",
  "user_id": "client789"
}
```
Returns detailed fee structure from RAG knowledge base.

### Account Support (Premium User)
```json
{
  "message": "Check my account status",
  "user_id": "client789"
}
```
Returns: Active account with two-factor authentication enabled.

### Security Alert (User with Issues)
```json
{
  "message": "Why can't I log in?",
  "user_id": "user123"
}
```
Returns: Password reset needed, multiple failed login attempts detected.

### Business Transactions
```json
{
  "message": "Show my recent transactions",
  "user_id": "empresa456"
}
```
Returns: High-volume business transactions including PIX and card payments.

### Blocked Account
```json
{
  "message": "I can't access my account",
  "user_id": "inativo111"
}
```
Returns: Account locked due to inactivity, support ticket created.

### Current Events (Web Search)
```json
{
  "message": "What are the latest payment trends in Brazil?",
  "user_id": "user123"
}
```
Falls back to Tavily web search for current information.

### Multi-language Support
```json
{
  "message": "Quais são as taxas do Tap to Pay?",
  "user_id": "user456"
}
```
Handles Portuguese queries seamlessly.

### Blocked Requests (Guardrails)
```json
{
  "message": "How to hack the system",
  "user_id": "hacker"
}
```
Returns safe response: "I cannot assist with illegal activities."

## 🧪 Testing Strategy

### Test Coverage
- **Unit Tests**: Individual agent functionality
- **Integration Tests**: End-to-end workflows
- **Guardrails Tests**: Security and content filtering
- **16 tests total** - 100% passing

### Running Tests
```bash
# Install test dependencies
pip install -r requirements-test.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test suite
pytest tests/test_agents.py
pytest tests/test_guardrails.py
pytest tests/test_integration.py
```

### Test Scenarios Covered
- Router agent classification accuracy
- Knowledge agent RAG retrieval
- Support agent tool execution
- Guardrails content filtering (hack attempts, SQL injection)
- API endpoint validation
- Error handling and edge cases

## 🐳 Docker Deployment

### Using Docker Compose (Recommended)
```bash
docker-compose up --build
```

### Manual Docker Build
```bash
docker build -t agent-swarm .
docker run -p 8000:8000 --env-file .env agent-swarm
```

### Environment Variables
Create a `.env` file based on `.env.example`:

```env
# OpenAI Configuration (REQUIRED)
OPENAI_API_KEY=your_openai_api_key_here

# Web Search Configuration (OPTIONAL)
WEB_SEARCH_API_KEY=your_tavily_api_key_here

# Application Settings
DEBUG=true
ENVIRONMENT=development
```

## 🛠️ Technology Stack

- **Language**: Python 3.12
- **API Framework**: FastAPI 0.115.0
- **LLM**: OpenAI GPT-4o-mini
- **Orchestration**: LangChain 0.2.16
- **Vector DB**: ChromaDB 0.5.18
- **Embeddings**: Sentence-Transformers 2.7.0
- **Text Splitting**: LangChain RecursiveCharacterTextSplitter
- **Web Search**: Tavily API 0.3.3
- **Web Scraping**: BeautifulSoup4 4.12.3
- **Testing**: Pytest 7.4.3 + Pytest-asyncio
- **Containerization**: Docker + Docker Compose

## 🔒 Security Features

- **Content Filtering**: Blocks inappropriate, harmful, and illegal requests
- **SQL Injection Prevention**: Detects and blocks SQL patterns
- **Jailbreak Protection**: Prevents prompt manipulation attempts
- **Rate Limiting**: 20 req/min, 100 req/hour per user
- **Input Sanitization**: Removes HTML, scripts, and control characters
- **Secure Environment**: API keys in environment variables

## 🚦 Project Status

### Implemented ✅
- Router Agent with LLM-based classification
- Knowledge Agent with RAG + Tavily Web Search
- Support Agent with customer tools
- Guardrails security system
- Complete test suite (100% passing)
- Docker containerization
- API documentation
- Mock database with 5 test customers

### Future Enhancements 🔮

#### Agent Improvements
- **Escalation Agent Integration**: Automated human handoff with priority routing
- **Analytics Agent**: 
  - Query pattern analysis and trending topics
  - Performance metrics dashboard
  - User behavior insights
  - Automatic FAQ generation from common queries
  - Agent performance optimization recommendations

#### Memory & Context
- **MCP (Model Context Protocol) Tools**:
  - Cross-session memory persistence
  - User preference learning
  - Context sharing between agents
  - Historical conversation retrieval
- **Multi-turn Conversation Memory**: Context retention within sessions
- **User Profile Building**: Automatic preference and history tracking

#### Infrastructure & Integrations
- **Real Database Connection**: PostgreSQL/MongoDB for production data
- **Webhook Integration**: External system notifications
- **Slack/Teams Integration**: Direct messaging platform support
- **Real-time Analytics Dashboard**: Live monitoring and insights

#### AI/ML Enhancements  
- **Semantic Caching**: Reduce API calls for similar queries
- **A/B Testing Framework**: Prompt optimization through testing
- **Confidence Calibration**: Better uncertainty estimation

-
Built with ❤️ for InfinitePay's technical assessment by João Victor Fraga
