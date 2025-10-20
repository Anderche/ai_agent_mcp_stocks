#!/usr/bin/env python3
"""
MCP Client for Financial Data Tools
Client that interacts with the official MCP server.
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
import subprocess
import os
import sys
import importlib.util

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FinancialMCPClient:
    """MCP Client for interacting with the financial MCP server."""
    
    def __init__(self):
        """Initialize the MCP client."""
        self.server_process = None
        self.server_script = "mcp_server.py"
        self.server_instance = None
        logger.info("Financial MCP Client initialized")
    
    async def start_server(self):
        """Start the MCP server process."""
        try:
            # Import and create server instance directly
            from mcp_server import FinancialMCPServer
            self.server_instance = FinancialMCPServer()
            logger.info("MCP server instance created")
        except Exception as e:
            logger.error(f"Failed to start MCP server: {e}")
            raise
    
    async def stop_server(self):
        """Stop the MCP server process."""
        if self.server_instance:
            self.server_instance = None
            logger.info("MCP server stopped")
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on the MCP server."""
        try:
            if not self.server_instance:
                return {"error": "Server not started"}
            
            # Call the appropriate method on the server instance
            if tool_name == "get_market_data":
                return await self.server_instance.get_market_data(**arguments)
            elif tool_name == "get_options_flow":
                return await self.server_instance.get_options_flow(**arguments)
            elif tool_name == "get_volatility_metrics":
                return await self.server_instance.get_volatility_metrics(**arguments)
            elif tool_name == "search_financial_news":
                return await self.server_instance.search_financial_news(**arguments)
            elif tool_name == "get_social_sentiment":
                return await self.server_instance.get_social_sentiment(**arguments)
            elif tool_name == "get_economic_calendar":
                return await self.server_instance.get_economic_calendar(**arguments)
            elif tool_name == "analyze_correlation":
                return await self.server_instance.analyze_correlation(**arguments)
            elif tool_name == "detect_anomalies":
                return await self.server_instance.detect_anomalies(**arguments)
            elif tool_name == "generate_insights":
                return await self.server_instance.generate_insights(**arguments)
            else:
                return {"error": f"Unknown tool: {tool_name}"}
            
        except Exception as e:
            logger.error(f"Error calling tool {tool_name}: {e}")
            return {"error": str(e)}
    
    async def get_market_data(self, symbols: List[str], timeframe: str = "1d") -> Dict[str, Any]:
        """Get market data using MCP."""
        return await self.call_tool("get_market_data", {
            "symbols": symbols,
            "timeframe": timeframe
        })
    
    async def get_volatility_metrics(self, symbol: str) -> Dict[str, Any]:
        """Get volatility metrics using MCP."""
        return await self.call_tool("get_volatility_metrics", {
            "symbol": symbol
        })
    
    async def search_financial_news(self, query: str, timeframe: str = "24h") -> List[Dict[str, Any]]:
        """Search financial news using MCP."""
        result = await self.call_tool("search_financial_news", {
            "query": query,
            "timeframe": timeframe
        })
        return result if isinstance(result, list) else [result]
    
    async def get_social_sentiment(self, symbol: str) -> Dict[str, Any]:
        """Get social sentiment using MCP."""
        return await self.call_tool("get_social_sentiment", {
            "symbol": symbol
        })
    
    async def analyze_correlation(self, symbols: List[str]) -> Dict[str, Any]:
        """Analyze correlation using MCP."""
        return await self.call_tool("analyze_correlation", {
            "symbols": symbols
        })
    
    async def detect_anomalies(self, symbol: str, threshold: float = 0.05) -> Dict[str, Any]:
        """Detect anomalies using MCP."""
        return await self.call_tool("detect_anomalies", {
            "symbol": symbol,
            "threshold": threshold
        })
    
    async def get_sector_performance(self) -> Dict[str, Any]:
        """Get sector performance data using MCP."""
        return await self.call_tool("get_sector_performance", {})
    
    async def get_economic_calendar(self, timeframe: str = "today") -> List[Dict[str, Any]]:
        """Get economic calendar using MCP."""
        result = await self.call_tool("get_economic_calendar", {
            "date_range": timeframe
        })
        return result if isinstance(result, list) else [result]
    
    async def get_market_breadth(self) -> Dict[str, Any]:
        """Get market breadth indicators using MCP."""
        return await self.call_tool("get_market_breadth", {})
    
    async def get_options_flow(self, symbol: str = "SPY") -> Dict[str, Any]:
        """Get options flow data using MCP."""
        return await self.call_tool("get_options_flow", {"symbol": symbol})
    
    async def get_institutional_flows(self) -> Dict[str, Any]:
        """Get institutional flow data using MCP."""
        return await self.call_tool("get_institutional_flows", {})
    
    async def get_correlation_analysis(self, symbols: List[str]) -> Dict[str, Any]:
        """Get correlation analysis using MCP."""
        return await self.call_tool("get_correlation_analysis", {
            "symbols": symbols
        })

# Example usage
async def main():
    """Example usage of the MCP client."""
    client = FinancialMCPClient()
    
    try:
        # Start server
        await client.start_server()
        
        # Test market data
        print("Testing market data...")
        market_data = await client.get_market_data(["AAPL", "MSFT"], "1d")
        print("Market Data:", json.dumps(market_data, indent=2))
        
        # Test volatility
        print("\nTesting volatility...")
        volatility = await client.get_volatility_metrics("AAPL")
        print("Volatility:", json.dumps(volatility, indent=2))
        
        # Test correlation
        print("\nTesting correlation...")
        correlation = await client.analyze_correlation(["SPY", "QQQ"])
        print("Correlation:", json.dumps(correlation, indent=2))
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        # Stop server
        await client.stop_server()

if __name__ == "__main__":
    asyncio.run(main())
