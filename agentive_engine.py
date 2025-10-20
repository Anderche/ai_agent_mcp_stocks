#!/usr/bin/env python3
"""
Simple Agentive Engine for Autonomous Market Research
Implements query analysis, tool selection, and autonomous decision-making.
"""

import asyncio
import logging
import re
from typing import Dict, List, Optional, Any
from datetime import datetime
import json

from mcp_client import FinancialMCPClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleAgentiveEngine:
    """Simple agentive engine for autonomous market research and decision-making."""
    
    def __init__(self):
        """Initialize the agentive engine with MCP server and session memory."""
        self.mcp_client = FinancialMCPClient()
        self.mcp_server_started = False
        self.session_memory = {}
        self.available_tools = [
            "get_market_data",
            "get_options_flow", 
            "get_volatility_metrics",
            "search_financial_news",
            "get_social_sentiment",
            "get_economic_calendar",
            "analyze_correlation",
            "detect_anomalies",
            "generate_insights"
        ]
        
        # Query patterns for tool selection
        self.query_patterns = {
            "market_data": [
                r"\b(price|prices?|stock|stocks?|market|trading|quote|quotes?)\b",
                r"\b(current|latest|now|today|intraday)\b",
                r"\b(SPY|QQQ|AAPL|MSFT|GOOGL|TSLA|NVDA)\b",
                r"\b(up|down|gains?|losses?|change|changes?)\b"
            ],
            "news": [
                r"\b(news|news|articles?|headlines?|rumors?|rumors?)\b",
                r"\b(what's|whats|why|how|why is|why are)\b",
                r"\b(driving|driving|affecting|impact|impacts?)\b",
                r"\b(earnings?|earnings?|announcement|announcements?)\b"
            ],
            "sentiment": [
                r"\b(sentiment|sentiment|mood|mood|feeling|feelings?)\b",
                r"\b(bullish|bearish|bull|bear|optimistic|pessimistic)\b",
                r"\b(social|social|twitter|reddit|forums?)\b"
            ],
            "analysis": [
                r"\b(analyze|analysis|correlation|correlations?|relationship)\b",
                r"\b(compare|comparison|vs|versus|against)\b",
                r"\b(pattern|patterns?|trend|trends?|anomaly|anomalies?)\b",
                r"\b(insight|insights?|prediction|predictions?|forecast)\b"
            ],
            "volatility": [
                r"\b(volatility|volatile|VIX|vix|risk|risky)\b",
                r"\b(options?|options?|calls?|puts?|strike)\b",
                r"\b(expiry|expiration|expires?)\b"
            ],
            "economic": [
                r"\b(economic|economy|GDP|inflation|interest|rates?)\b",
                r"\b(Fed|Federal|Reserve|FOMC|meeting)\b",
                r"\b(calendar|events?|releases?|data)\b"
            ]
        }
        
        logger.info("Simple Agentive Engine initialized")
    
    async def _ensure_mcp_server_started(self):
        """Ensure MCP server is started before making tool calls."""
        if not self.mcp_server_started:
            try:
                await self.mcp_client.start_server()
                self.mcp_server_started = True
                logger.info("MCP server started successfully")
            except Exception as e:
                logger.error(f"Failed to start MCP server: {e}")
                raise
    
    async def analyze_query(self, query: str) -> str:
        """Analyze user query and determine appropriate tool type."""
        query_lower = query.lower()
        
        # Store query in session memory
        if "session_id" not in self.session_memory:
            self.session_memory["session_id"] = datetime.now().isoformat()
        
        if "queries" not in self.session_memory:
            self.session_memory["queries"] = []
        
        self.session_memory["queries"].append({
            "query": query,
            "timestamp": datetime.now().isoformat()
        })
        
        # Score each tool type based on query patterns
        scores = {}
        for tool_type, patterns in self.query_patterns.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, query_lower))
                score += matches
            scores[tool_type] = score
        
        # Find the highest scoring tool type
        if scores:
            best_tool = max(scores.items(), key=lambda x: x[1])
            if best_tool[1] > 0:
                logger.info(f"Query analysis: {best_tool[0]} (score: {best_tool[1]})")
                return best_tool[0]
        
        # Default to market_data if no clear pattern matches
        logger.info("Query analysis: market_data (default)")
        return "market_data"
    
    async def execute_research(self, query: str, tool_type: str) -> str:
        """Execute research using the determined tool type."""
        try:
            logger.info(f"Executing research for query: '{query}' with tool type: {tool_type}")
            
            # Ensure MCP server is started
            await self._ensure_mcp_server_started()
            
            # Extract symbols from query if present
            symbols = self._extract_symbols(query)
            
            # Execute based on tool type
            if tool_type == "market_data":
                return await self._execute_market_data_research(query, symbols)
            elif tool_type == "news":
                return await self._execute_news_research(query)
            elif tool_type == "sentiment":
                return await self._execute_sentiment_research(query, symbols)
            elif tool_type == "analysis":
                return await self._execute_analysis_research(query, symbols)
            elif tool_type == "volatility":
                return await self._execute_volatility_research(query, symbols)
            elif tool_type == "economic":
                return await self._execute_economic_research(query)
            else:
                return await self._execute_market_data_research(query, symbols)
                
        except Exception as e:
            logger.error(f"Error executing research: {e}")
            return f"Error executing research: {str(e)}"
    
    async def _execute_market_data_research(self, query: str, symbols: List[str]) -> str:
        """Execute market data research."""
        try:
            # Default symbols if none specified
            if not symbols:
                symbols = ["SPY", "QQQ", "VXX", "SVXY"]
            
            # Get market data
            market_data = await self.mcp_client.get_market_data(symbols, "1d")
            
            # Check for errors in the response
            if isinstance(market_data, dict) and "error" in market_data:
                return f"❌ Error fetching market data: {market_data['error']}"
            
            # Format response
            response_parts = []
            response_parts.append(f"📊 **Market Data for {', '.join(symbols)}**")
            response_parts.append("")
            
            for symbol, data in market_data.items():
                if "error" in data:
                    response_parts.append(f"❌ {symbol}: {data['error']}")
                else:
                    price = data.get("current_price", 0)
                    change = data.get("change_percent", 0)
                    change_str = f"+{change:.2f}%" if change >= 0 else f"{change:.2f}%"
                    
                    response_parts.append(
                        f"**{symbol}**: ${price:.2f} ({change_str})"
                    )
            
            # Add session context
            if "queries" in self.session_memory and len(self.session_memory["queries"]) > 1:
                response_parts.append("")
                response_parts.append("💡 *Based on your previous queries, here's the current market snapshot.*")
            
            return "\n".join(response_parts)
            
        except Exception as e:
            logger.error(f"Error in market data research: {e}")
            return f"Error fetching market data: {str(e)}"
    
    async def _execute_news_research(self, query: str) -> str:
        """Execute news research."""
        try:
            # Extract search terms from query
            search_terms = self._extract_search_terms(query)
            
            # Search for news
            news_data = await self.mcp_client.search_financial_news(search_terms, "24h")
            
            # Check for errors in the response
            if not news_data:
                return f"❌ No news data received for: {search_terms}"
            
            if isinstance(news_data, list) and len(news_data) > 0 and "error" in news_data[0]:
                error_msg = news_data[0]['error']
                if "News API key not configured" in error_msg:
                    return f"❌ {error_msg}\n\n💡 To enable news search, please:\n1. Get a free NewsAPI key at https://newsapi.org/register\n2. Add NEWS_API_KEY or NEWSAPIKEY to your environment variables\n3. Restart the application"
                else:
                    return f"❌ Error fetching news: {error_msg}"
            
            if not news_data or (isinstance(news_data, list) and len(news_data) == 0):
                return f"❌ No news found for: {search_terms}"
            
            # Format response
            response_parts = []
            response_parts.append(f"📰 **Latest News for: {search_terms}**")
            response_parts.append("")
            
            for i, article in enumerate(news_data[:5]):  # Limit to 5 articles
                title = article.get("title", "No title")
                source = article.get("source", "Unknown source")
                published = article.get("publishedAt", "")
                
                # Format date
                if published:
                    try:
                        pub_date = datetime.fromisoformat(published.replace('Z', '+00:00'))
                        date_str = pub_date.strftime("%H:%M")
                    except:
                        date_str = published[:10]
                else:
                    date_str = "Unknown time"
                
                response_parts.append(f"**{i+1}.** {title}")
                response_parts.append(f"   *{source} • {date_str}*")
                response_parts.append("")
            
            return "\n".join(response_parts)
            
        except Exception as e:
            logger.error(f"Error in news research: {e}")
            return f"Error fetching news: {str(e)}"
    
    async def _execute_sentiment_research(self, query: str, symbols: List[str]) -> str:
        """Execute sentiment research."""
        try:
            if not symbols:
                symbols = ["SPY", "QQQ"]
            
            response_parts = []
            response_parts.append("😊 **Market Sentiment Analysis**")
            response_parts.append("")
            
            for symbol in symbols:
                sentiment_data = await self.mcp_client.get_social_sentiment(symbol)
                
                if "error" in sentiment_data:
                    response_parts.append(f"❌ {symbol}: {sentiment_data['error']}")
                else:
                    sentiment = sentiment_data.get("sentiment", "neutral")
                    confidence = sentiment_data.get("confidence", 0.5)
                    change = sentiment_data.get("price_change", 0)
                    
                    # Emoji for sentiment
                    emoji = "🟢" if sentiment == "bullish" else "🔴" if sentiment == "bearish" else "🟡"
                    
                    response_parts.append(
                        f"{emoji} **{symbol}**: {sentiment.title()} "
                        f"(confidence: {confidence:.1%}, change: {change:+.1f}%)"
                    )
            
            return "\n".join(response_parts)
            
        except Exception as e:
            logger.error(f"Error in sentiment research: {e}")
            return f"Error analyzing sentiment: {str(e)}"
    
    async def _execute_analysis_research(self, query: str, symbols: List[str]) -> str:
        """Execute analysis research."""
        try:
            if not symbols:
                symbols = ["SPY", "QQQ", "VXX"]
            
            response_parts = []
            response_parts.append("🔍 **Market Analysis**")
            response_parts.append("")
            
            # Get correlation analysis
            correlation_data = await self.mcp_client.analyze_correlation(symbols)
            
            if "error" in correlation_data:
                response_parts.append(f"❌ Correlation analysis failed: {correlation_data['error']}")
            else:
                correlations = correlation_data.get("correlations", {})
                if correlations:
                    response_parts.append("**Correlation Analysis:**")
                    for pair, corr in correlations.items():
                        strength = "Strong" if abs(corr) > 0.7 else "Moderate" if abs(corr) > 0.4 else "Weak"
                        response_parts.append(f"• {pair}: {corr:.2f} ({strength})")
                    response_parts.append("")
            
            # Get anomaly detection for first symbol
            if symbols:
                anomaly_data = await self.mcp_client.detect_anomalies(symbols[0])
                if "error" not in anomaly_data:
                    anomalies = anomaly_data.get("anomalies", [])
                    if anomalies:
                        response_parts.append(f"**Anomalies detected in {symbols[0]}:**")
                        for anomaly in anomalies[:3]:  # Show top 3
                            response_parts.append(
                                f"• {anomaly['date']}: {anomaly['return']:+.2%} "
                                f"(z-score: {anomaly['z_score']:.2f})"
                            )
                    else:
                        response_parts.append(f"No significant anomalies detected in {symbols[0]}")
            
            return "\n".join(response_parts)
            
        except Exception as e:
            logger.error(f"Error in analysis research: {e}")
            return f"Error performing analysis: {str(e)}"
    
    async def _execute_volatility_research(self, query: str, symbols: List[str]) -> str:
        """Execute volatility research."""
        try:
            if not symbols:
                symbols = ["SPY", "VXX"]
            
            response_parts = []
            response_parts.append("📈 **Volatility Analysis**")
            response_parts.append("")
            
            for symbol in symbols:
                volatility_data = await self.mcp_client.get_volatility_metrics(symbol)
                
                if "error" in volatility_data:
                    response_parts.append(f"❌ {symbol}: {volatility_data['error']}")
                else:
                    volatility = volatility_data.get("volatility_percent", 0)
                    vix_data = volatility_data.get("vix_data", {})
                    
                    response_parts.append(f"**{symbol}**: {volatility:.1f}% annualized volatility")
                    
                    if vix_data:
                        current_vix = vix_data.get("current_vix", 0)
                        vix_change = vix_data.get("vix_change", 0)
                        response_parts.append(f"**VIX**: {current_vix:.1f} ({vix_change:+.1f})")
            
            return "\n".join(response_parts)
            
        except Exception as e:
            logger.error(f"Error in volatility research: {e}")
            return f"Error analyzing volatility: {str(e)}"
    
    async def _execute_economic_research(self, query: str) -> str:
        """Execute economic research."""
        try:
            # Get economic calendar
            calendar_data = await self.mcp_client.get_economic_calendar("week")
            
            # Check for errors in the response
            if not calendar_data:
                return "❌ No economic calendar data received"
            
            if isinstance(calendar_data, list) and len(calendar_data) > 0 and "error" in calendar_data[0]:
                return f"❌ Error fetching economic calendar: {calendar_data[0]['error']}"
            
            if not calendar_data or (isinstance(calendar_data, list) and len(calendar_data) == 0):
                return "❌ No economic calendar data available"
            
            response_parts = []
            response_parts.append("📅 **Economic Calendar**")
            response_parts.append("")
            
            for event in calendar_data[:5]:  # Show top 5 events
                event_name = event.get("event", "Unknown event")
                date = event.get("date", "Unknown date")
                time = event.get("time", "")
                importance = event.get("importance", "medium")
                description = event.get("description", "")
                
                # Importance emoji
                importance_emoji = "🔴" if importance == "high" else "🟡" if importance == "medium" else "🟢"
                
                response_parts.append(f"{importance_emoji} **{event_name}**")
                response_parts.append(f"   *{date} {time}*")
                if description:
                    response_parts.append(f"   {description}")
                response_parts.append("")
            
            return "\n".join(response_parts)
            
        except Exception as e:
            logger.error(f"Error in economic research: {e}")
            return f"Error fetching economic data: {str(e)}"
    
    def _extract_symbols(self, query: str) -> List[str]:
        """Extract stock symbols from query."""
        # Common stock symbols
        symbols = []
        query_upper = query.upper()
        
        # Check for common symbols
        common_symbols = [
            "SPY", "QQQ", "VXX", "SVXY", "AAPL", "MSFT", "GOOGL", "TSLA", 
            "NVDA", "AMZN", "META", "NFLX", "AMD", "INTC", "CRM", "ORCL"
        ]
        
        for symbol in common_symbols:
            if symbol in query_upper:
                symbols.append(symbol)
        
        return symbols
    
    def _extract_search_terms(self, query: str) -> str:
        """Extract search terms from query."""
        # Remove common words and extract meaningful terms
        stop_words = {
            "what", "is", "are", "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by",
            "show", "me", "latest", "about", "news", "what's", "whats", "get", "find", "search"
        }
        
        words = query.lower().split()
        search_terms = [word for word in words if word not in stop_words and len(word) > 2]
        
        # If no meaningful terms found, try to extract stock symbols
        if not search_terms:
            # Look for common stock symbols
            symbols = []
            query_upper = query.upper()
            common_symbols = [
                "SPY", "QQQ", "VXX", "SVXY", "AAPL", "MSFT", "GOOGL", "TSLA", 
                "NVDA", "AMZN", "META", "NFLX", "AMD", "INTC", "CRM", "ORCL"
            ]
            
            for symbol in common_symbols:
                if symbol in query_upper:
                    symbols.append(symbol)
            
            if symbols:
                return " ".join(symbols)
        
        return " ".join(search_terms) if search_terms else "market news"
    
    def get_session_context(self) -> Dict:
        """Get current session context."""
        return {
            "session_id": self.session_memory.get("session_id"),
            "query_count": len(self.session_memory.get("queries", [])),
            "last_query": self.session_memory.get("queries", [{}])[-1] if self.session_memory.get("queries") else None
        }
    
    async def cleanup(self):
        """Cleanup resources and stop MCP server."""
        if self.mcp_server_started and self.mcp_client:
            try:
                await self.mcp_client.stop_server()
                self.mcp_server_started = False
                logger.info("MCP server stopped")
            except Exception as e:
                logger.error(f"Error stopping MCP server: {e}")

# Example usage
async def main():
    """Example usage of the agentive engine."""
    engine = SimpleAgentiveEngine()
    
    # Test queries
    test_queries = [
        "What's the current price of AAPL?",
        "Why is SPY dropping today?",
        "Show me the latest news about Tesla",
        "What's the sentiment around QQQ?",
        "Analyze the correlation between SPY and VXX"
    ]
    
    try:
        for query in test_queries:
            print(f"\nQuery: {query}")
            tool_type = await engine.analyze_query(query)
            response = await engine.execute_research(query, tool_type)
            print(f"Response: {response}")
    finally:
        await engine.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
