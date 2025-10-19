#!/usr/bin/env python3
"""
MCP Server for Financial Data Tools
Implements the Model Context Protocol for autonomous market research.
"""

import asyncio
import json
import logging
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import os
import requests
import yfinance as yf
import pandas as pd
from dataclasses import dataclass

# MCP imports
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
    Tool,
    TextContent,
    ImageContent
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class MCPTool:
    """Represents an MCP tool with its metadata."""
    name: str
    description: str
    parameters: Dict[str, Any]

class FinancialMCPServer:
    """MCP Server implementing financial data tools for autonomous market research."""
    
    def __init__(self):
        """Initialize the MCP server with data sources and caching."""
        self.news_api_key = os.getenv('NEWS_API_KEY')
        self.fred_api_key = os.getenv('FRED_API_KEY')
        
        # Initialize database for caching
        self.init_database()
        
        # Initialize MCP server
        self.server = Server("financial-mcp-server")
        
        # Register MCP handlers
        self._register_mcp_handlers()
        
        # Session memory for context
        self.session_memory = {}
        
        logger.info("Financial MCP Server initialized with official MCP framework")
    
    def init_database(self):
        """Initialize SQLite database for caching and rate limiting."""
        self.db_path = "financial_data.db"
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Create tables for caching
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS market_data_cache (
                    symbol TEXT,
                    data_type TEXT,
                    timestamp DATETIME,
                    data TEXT,
                    PRIMARY KEY (symbol, data_type, timestamp)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS news_cache (
                    query TEXT,
                    timestamp DATETIME,
                    data TEXT,
                    PRIMARY KEY (query, timestamp)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS api_usage (
                    api_name TEXT,
                    timestamp DATETIME,
                    calls INTEGER,
                    PRIMARY KEY (api_name, timestamp)
                )
            ''')
            
            conn.commit()
    
    def _register_mcp_handlers(self):
        """Register MCP handlers for tools and initialization."""
        
        @self.server.list_tools()
        async def list_tools() -> ListToolsResult:
            """List available MCP tools."""
            tools = [
                Tool(
                    name="get_market_data",
                    description="Get real-time market data for specified symbols",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "symbols": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of stock symbols to fetch data for"
                            },
                            "timeframe": {
                                "type": "string",
                                "enum": ["1d", "5d", "1mo", "3mo", "6mo", "1y"],
                                "description": "Timeframe for historical data"
                            }
                        },
                        "required": ["symbols"]
                    }
                ),
                Tool(
                    name="get_options_flow",
                    description="Get options flow data for a symbol",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "symbol": {
                                "type": "string",
                                "description": "Stock symbol to get options data for"
                            },
                            "expiry": {
                                "type": "string",
                                "description": "Options expiry date (YYYY-MM-DD)"
                            }
                        },
                        "required": ["symbol"]
                    }
                ),
                Tool(
                    name="get_volatility_metrics",
                    description="Get volatility metrics for a symbol",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "symbol": {
                                "type": "string",
                                "description": "Stock symbol to get volatility data for"
                            }
                        },
                        "required": ["symbol"]
                    }
                ),
                Tool(
                    name="search_financial_news",
                    description="Search for financial news articles",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query for news articles"
                            },
                            "timeframe": {
                                "type": "string",
                                "enum": ["1h", "24h", "7d", "30d"],
                                "description": "Timeframe for news search"
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="get_social_sentiment",
                    description="Get social media sentiment for a symbol",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "symbol": {
                                "type": "string",
                                "description": "Stock symbol to get sentiment for"
                            }
                        },
                        "required": ["symbol"]
                    }
                ),
                Tool(
                    name="get_economic_calendar",
                    description="Get economic calendar events",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "date_range": {
                                "type": "string",
                                "enum": ["today", "week", "month"],
                                "description": "Date range for economic events"
                            }
                        },
                        "required": ["date_range"]
                    }
                ),
                Tool(
                    name="analyze_correlation",
                    description="Analyze correlation between multiple symbols",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "symbols": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of symbols to analyze correlation for"
                            }
                        },
                        "required": ["symbols"]
                    }
                ),
                Tool(
                    name="detect_anomalies",
                    description="Detect anomalies in price data",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "symbol": {
                                "type": "string",
                                "description": "Stock symbol to analyze"
                            },
                            "threshold": {
                                "type": "number",
                                "description": "Anomaly detection threshold (0.0-1.0)"
                            }
                        },
                        "required": ["symbol"]
                    }
                ),
                Tool(
                    name="generate_insights",
                    description="Generate insights from market data",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "data": {
                                "type": "object",
                                "description": "Market data to analyze"
                            }
                        },
                        "required": ["data"]
                    }
                )
            ]
            return ListToolsResult(tools=tools)
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> CallToolResult:
            """Handle tool calls."""
            try:
                if name == "get_market_data":
                    result = await self.get_market_data(**arguments)
                elif name == "get_options_flow":
                    result = await self.get_options_flow(**arguments)
                elif name == "get_volatility_metrics":
                    result = await self.get_volatility_metrics(**arguments)
                elif name == "search_financial_news":
                    result = await self.search_financial_news(**arguments)
                elif name == "get_social_sentiment":
                    result = await self.get_social_sentiment(**arguments)
                elif name == "get_economic_calendar":
                    result = await self.get_economic_calendar(**arguments)
                elif name == "analyze_correlation":
                    result = await self.analyze_correlation(**arguments)
                elif name == "detect_anomalies":
                    result = await self.detect_anomalies(**arguments)
                elif name == "generate_insights":
                    result = await self.generate_insights(**arguments)
                else:
                    result = {"error": f"Unknown tool: {name}"}
                
                return CallToolResult(
                    content=[TextContent(type="text", text=json.dumps(result, indent=2))]
                )
            except Exception as e:
                return CallToolResult(
                    content=[TextContent(type="text", text=f"Error: {str(e)}")]
                )
    
    async def start_mcp_server(self):
        """Start the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="financial-mcp-server",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=None,
                        experimental_capabilities=None,
                    ),
                ),
            )
    
    async def get_market_data(self, symbols: List[str], timeframe: str = "1d") -> Dict:
        """Get real-time market data for specified symbols."""
        try:
            # Check cache first
            cached_data = self._get_cached_data("market_data", symbols[0] if symbols else "")
            if cached_data and self._is_cache_valid(cached_data, minutes=5):
                logger.info(f"Returning cached market data for {symbols}")
                return cached_data
            
            market_data = {}
            
            for symbol in symbols:
                try:
                    # Use yfinance for market data
                    ticker = yf.Ticker(symbol)
                    
                    # Get current data
                    info = ticker.info
                    hist = ticker.history(period=timeframe)
                    
                    if not hist.empty:
                        latest = hist.iloc[-1]
                        prev = hist.iloc[-2] if len(hist) > 1 else latest
                        
                        market_data[symbol] = {
                            "symbol": symbol,
                            "current_price": float(latest['Close']),
                            "open": float(latest['Open']),
                            "high": float(latest['High']),
                            "low": float(latest['Low']),
                            "volume": int(latest['Volume']),
                            "change": float(latest['Close'] - prev['Close']),
                            "change_percent": float(((latest['Close'] - prev['Close']) / prev['Close']) * 100),
                            "timestamp": datetime.now().isoformat()
                        }
                    else:
                        market_data[symbol] = {
                            "symbol": symbol,
                            "error": "No data available"
                        }
                    
                    # Rate limiting
                    await asyncio.sleep(0.5)
                    
                except Exception as e:
                    logger.error(f"Error fetching data for {symbol}: {e}")
                    market_data[symbol] = {
                        "symbol": symbol,
                        "error": str(e)
                    }
            
            # Cache the results
            self._cache_data("market_data", symbols[0] if symbols else "", market_data)
            
            return market_data
            
        except Exception as e:
            logger.error(f"Error in get_market_data: {e}")
            return {"error": str(e)}
    
    async def get_options_flow(self, symbol: str, expiry: Optional[str] = None) -> Dict:
        """Get options flow data for a symbol."""
        try:
            # This is a simplified implementation
            # In a real implementation, you'd use a proper options data provider
            ticker = yf.Ticker(symbol)
            
            # Get options chain
            options_chain = ticker.option_chain()
            
            if options_chain.calls is not None and not options_chain.calls.empty:
                calls_data = options_chain.calls.head(10).to_dict('records')
            else:
                calls_data = []
            
            if options_chain.puts is not None and not options_chain.puts.empty:
                puts_data = options_chain.puts.head(10).to_dict('records')
            else:
                puts_data = []
            
            return {
                "symbol": symbol,
                "calls": calls_data,
                "puts": puts_data,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in get_options_flow: {e}")
            return {"error": str(e)}
    
    async def get_volatility_metrics(self, symbol: str) -> Dict:
        """Get volatility metrics for a symbol."""
        try:
            ticker = yf.Ticker(symbol)
            
            # Get historical data for volatility calculation
            hist = ticker.history(period="30d")
            
            if hist.empty:
                return {"error": "No historical data available"}
            
            # Calculate volatility metrics
            returns = hist['Close'].pct_change().dropna()
            volatility = returns.std() * (252 ** 0.5)  # Annualized volatility
            
            # Calculate VIX-like metrics if available
            vix_data = {}
            try:
                vix_ticker = yf.Ticker("^VIX")
                vix_hist = vix_ticker.history(period="5d")
                if not vix_hist.empty:
                    vix_data = {
                        "current_vix": float(vix_hist['Close'].iloc[-1]),
                        "vix_change": float(vix_hist['Close'].iloc[-1] - vix_hist['Close'].iloc[-2])
                    }
            except:
                pass
            
            return {
                "symbol": symbol,
                "volatility_30d": float(volatility),
                "volatility_percent": float(volatility * 100),
                "vix_data": vix_data,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in get_volatility_metrics: {e}")
            return {"error": str(e)}
    
    async def search_financial_news(self, query: str, timeframe: str = "24h") -> List[Dict]:
        """Search for financial news articles."""
        try:
            if not self.news_api_key:
                return [{"error": "News API key not configured"}]
            
            # Check cache first
            cached_data = self._get_cached_data("news", query)
            if cached_data and self._is_cache_valid(cached_data, minutes=30):
                logger.info(f"Returning cached news for query: {query}")
                return cached_data
            
            # Calculate date range
            now = datetime.now()
            if timeframe == "1h":
                from_date = now - timedelta(hours=1)
            elif timeframe == "24h":
                from_date = now - timedelta(days=1)
            elif timeframe == "7d":
                from_date = now - timedelta(days=7)
            elif timeframe == "30d":
                from_date = now - timedelta(days=30)
            else:
                from_date = now - timedelta(days=1)
            
            # Search news
            url = "https://newsapi.org/v2/everything"
            params = {
                "q": query,
                "from": from_date.strftime("%Y-%m-%d"),
                "sortBy": "publishedAt",
                "language": "en",
                "apiKey": self.news_api_key,
                "pageSize": 20
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                articles = []
                
                for article in data.get("articles", []):
                    articles.append({
                        "title": article.get("title", ""),
                        "description": article.get("description", ""),
                        "url": article.get("url", ""),
                        "publishedAt": article.get("publishedAt", ""),
                        "source": article.get("source", {}).get("name", "")
                    })
                
                # Cache the results
                self._cache_data("news", query, articles)
                
                return articles
            else:
                return [{"error": f"News API error: {response.status_code}"}]
                
        except Exception as e:
            logger.error(f"Error in search_financial_news: {e}")
            return [{"error": str(e)}]
    
    async def get_social_sentiment(self, symbol: str) -> Dict:
        """Get social media sentiment for a symbol."""
        try:
            # This is a simplified implementation
            # In a real implementation, you'd integrate with social media APIs
            # For now, we'll return mock data based on price movements
            
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="5d")
            
            if hist.empty:
                return {"error": "No data available for sentiment analysis"}
            
            # Simple sentiment based on recent price movement
            recent_change = hist['Close'].iloc[-1] - hist['Close'].iloc[-2]
            change_percent = (recent_change / hist['Close'].iloc[-2]) * 100
            
            if change_percent > 2:
                sentiment = "bullish"
                confidence = min(0.8, abs(change_percent) / 10)
            elif change_percent < -2:
                sentiment = "bearish"
                confidence = min(0.8, abs(change_percent) / 10)
            else:
                sentiment = "neutral"
                confidence = 0.5
            
            return {
                "symbol": symbol,
                "sentiment": sentiment,
                "confidence": confidence,
                "price_change": float(change_percent),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in get_social_sentiment: {e}")
            return {"error": str(e)}
    
    async def get_economic_calendar(self, date_range: str) -> List[Dict]:
        """Get economic calendar events."""
        try:
            # This is a simplified implementation
            # In a real implementation, you'd use a proper economic calendar API
            
            events = [
                {
                    "event": "Federal Reserve Meeting",
                    "date": "2024-01-31",
                    "time": "14:00",
                    "importance": "high",
                    "description": "FOMC interest rate decision"
                },
                {
                    "event": "Non-Farm Payrolls",
                    "date": "2024-02-02",
                    "time": "08:30",
                    "importance": "high",
                    "description": "Employment data release"
                }
            ]
            
            return events
            
        except Exception as e:
            logger.error(f"Error in get_economic_calendar: {e}")
            return [{"error": str(e)}]
    
    async def analyze_correlation(self, symbols: List[str]) -> Dict:
        """Analyze correlation between multiple symbols."""
        try:
            if len(symbols) < 2:
                return {"error": "At least 2 symbols required for correlation analysis"}
            
            # Get historical data for all symbols
            data = {}
            for symbol in symbols:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period="30d")
                if not hist.empty:
                    data[symbol] = hist['Close']
            
            if len(data) < 2:
                return {"error": "Insufficient data for correlation analysis"}
            
            # Calculate correlation matrix
            df = pd.DataFrame(data)
            correlation_matrix = df.corr()
            
            # Get pairwise correlations
            correlations = {}
            for i, symbol1 in enumerate(symbols):
                for j, symbol2 in enumerate(symbols):
                    if i < j and symbol1 in correlation_matrix.index and symbol2 in correlation_matrix.columns:
                        correlations[f"{symbol1}-{symbol2}"] = float(correlation_matrix.loc[symbol1, symbol2])
            
            return {
                "symbols": symbols,
                "correlations": correlations,
                "matrix": correlation_matrix.to_dict(),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in analyze_correlation: {e}")
            return {"error": str(e)}
    
    async def detect_anomalies(self, symbol: str, threshold: float = 0.05) -> Dict:
        """Detect anomalies in price data."""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="30d")
            
            if hist.empty:
                return {"error": "No historical data available"}
            
            # Calculate price changes
            returns = hist['Close'].pct_change().dropna()
            
            # Simple anomaly detection using standard deviation
            mean_return = returns.mean()
            std_return = returns.std()
            
            anomalies = []
            for i, (date, return_val) in enumerate(returns.items()):
                if abs(return_val - mean_return) > threshold * std_return:
                    anomalies.append({
                        "date": date.strftime("%Y-%m-%d"),
                        "return": float(return_val),
                        "price": float(hist['Close'].iloc[i]),
                        "z_score": float((return_val - mean_return) / std_return)
                    })
            
            return {
                "symbol": symbol,
                "anomalies": anomalies,
                "threshold": threshold,
                "total_anomalies": len(anomalies),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in detect_anomalies: {e}")
            return {"error": str(e)}
    
    async def generate_insights(self, data: Dict) -> str:
        """Generate insights from market data."""
        try:
            # This is a simplified implementation
            # In a real implementation, you'd use more sophisticated analysis
            
            insights = []
            
            if "market_data" in data:
                market_data = data["market_data"]
                for symbol, info in market_data.items():
                    if "change_percent" in info:
                        change = info["change_percent"]
                        if change > 5:
                            insights.append(f"{symbol} shows strong bullish momentum (+{change:.1f}%)")
                        elif change < -5:
                            insights.append(f"{symbol} shows strong bearish momentum ({change:.1f}%)")
            
            if "correlations" in data:
                correlations = data["correlations"]
                for pair, corr in correlations.items():
                    if abs(corr) > 0.8:
                        insights.append(f"High correlation between {pair} ({corr:.2f})")
            
            if not insights:
                insights.append("No significant patterns detected in the data")
            
            return "\n".join(insights)
            
        except Exception as e:
            logger.error(f"Error in generate_insights: {e}")
            return f"Error generating insights: {str(e)}"
    
    def _get_cached_data(self, data_type: str, key: str) -> Optional[Any]:
        """Get cached data from database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT data FROM market_data_cache WHERE symbol = ? AND data_type = ? ORDER BY timestamp DESC LIMIT 1",
                    (key, data_type)
                )
                result = cursor.fetchone()
                if result:
                    return json.loads(result[0])
        except Exception as e:
            logger.error(f"Error getting cached data: {e}")
        return None
    
    def _cache_data(self, data_type: str, key: str, data: Any):
        """Cache data in database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT OR REPLACE INTO market_data_cache (symbol, data_type, timestamp, data) VALUES (?, ?, ?, ?)",
                    (key, data_type, datetime.now().isoformat(), json.dumps(data))
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Error caching data: {e}")
    
    def _is_cache_valid(self, data: Any, minutes: int = 5) -> bool:
        """Check if cached data is still valid."""
        # Simplified implementation - in practice you'd check timestamps
        return True

# Example usage
async def main():
    """Start the MCP server."""
    server = FinancialMCPServer()
    await server.start_mcp_server()

if __name__ == "__main__":
    asyncio.run(main())
