# Technical Specification: Agentive Market Research Bot

## Overview
Extend the existing market agent into an interactive, agentive AI system using Claude MCP (Model Context Protocol) for autonomous market research and real-time query responses. The system will demonstrate true agentive behavior through autonomous decision-making, dynamic goal pursuit, interactive reasoning, and context-aware tool selection.

## Architecture

### Core Components
- **MCP Server**: Custom MCP server implementing financial data tools
- **Claude Integration**: Direct Claude API with MCP tool calling capabilities
- **Telegram Interface**: Enhanced bot with natural language query processing
- **Data Pipeline**: Real-time data aggregation from multiple sources
- **Agentive Engine**: Autonomous decision-making and goal pursuit system

### MCP Tools Implementation

#### 1. Market Data Tools
```python
@mcp_tool
async def get_market_data(symbols: List[str], timeframe: str) -> Dict

@mcp_tool  
async def get_options_flow(symbol: str, expiry: str) -> Dict

@mcp_tool
async def get_volatility_metrics(symbol: str) -> Dict
```

#### 2. News & Sentiment Tools
```python
@mcp_tool
async def search_financial_news(query: str, timeframe: str) -> List[Dict]

@mcp_tool
async def get_social_sentiment(symbol: str) -> Dict

@mcp_tool
async def get_economic_calendar(date_range: str) -> List[Dict]
```

#### 3. Analysis Tools
```python
@mcp_tool
async def analyze_correlation(symbols: List[str]) -> Dict

@mcp_tool
async def detect_anomalies(symbol: str, threshold: float) -> Dict

@mcp_tool
async def generate_insights(data: Dict) -> str
```

## Implementation Details

### MCP Server Structure
```python
class FinancialMCPServer:
    def __init__(self):
        self.news_api = NewsAPI()
        self.market_api = MarketDataAPI()
        self.sentiment_api = SentimentAPI()
    
    async def handle_tool_call(self, tool_name: str, params: Dict) -> Any:
        # Route to appropriate tool implementation
```

### Simplified Telegram Handler
```python
async def handle_query(self, update: Update, context):
    query = update.message.text
    
    # Simple agentive processing
    tool_type = await self.agentive_engine.analyze_query(query)
    response = await self.agentive_engine.execute_research(query, tool_type)
    
    await update.message.reply_text(response)
```

### Simplified Agentive Engine
```python
class SimpleAgentiveEngine:
    def __init__(self):
        self.session_memory = {}
        self.available_tools = ["market_data", "news", "analysis"]
    
    async def analyze_query(self, query: str) -> str:
        # query analysis and tool selection
        if "news" in query.lower():
            return "news"
        elif "price" in query.lower() or "chart" in query.lower():
            return "market_data"
        else:
            return "analysis"
    
    async def execute_research(self, query: str, tool_type: str) -> str:
        # Simple tool execution based on query type
        pass
```

### Data Sources Integration
- **Market Data**: Yahoo Finance (free tier)
- **News**: NewsAPI (free tier)
- **Economic**: FRED API (free)

## Simplified Agentive Capabilities

### Autonomous Decision-Making
- **Query Analysis**: Simple keyword-based tool selection
- **Tool Routing**: Directs queries to appropriate data sources
- **Response Generation**: Combines data with Claude's analysis

### Streamlined Research
- **Single-Tool Focus**: One primary tool per query for simplicity
- **Caching**: Simple SQLite storage for recent data
- **Session Context**: Maintains conversation context within session

## Key Features

### Autonomous Research
- Claude analyzes user queries and determines required data sources
- Dynamic tool selection based on query complexity
- Multi-step research workflows (e.g., "Why is VIX dropping?" → news search → options flow → correlation analysis)

### Real-time Response Generation
- Context-aware responses using current market data
- Citation of data sources and confidence levels
- Follow-up question suggestions

### Enhanced User Experience
- Natural language queries: "What's driving SPY today?"
- Complex analysis: "Compare VIX and SVXY performance this week"
- Predictive insights: "What could cause a market reversal?"

## Technical Requirements
- **MCP Protocol**: Implement custom MCP server with financial tools
- **Claude Integration**: Use Claude 3.5 Sonnet with tool calling
- **Data Pipeline**: Simple aggregation from 3 free APIs
- **Local Storage**: SQLite for caching and state
- **Rate Limiting**: API usage tracking
- **Simplified Agentive Framework**: goal tracking and tool selection
- **Session Memory**: In-memory conversation state (no persistence)

## Conclusion
This simplified specification creates a personal portfolio project that demonstrates MCP integration with Claude for autonomous market research. The streamlined approach focuses on core functionality while maintaining the agentive concept through simple tool selection and data integration, making it achievable for a personal project with minimal infrastructure requirements.




