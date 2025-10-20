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

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FinancialMCPClient:
    """MCP Client for interacting with the financial MCP server."""
    
    def __init__(self):
        """Initialize the MCP client."""
        self.server_process = None
        self.server_script = "mcp_server.py"
        logger.info("Financial MCP Client initialized")
    
    async def start_server(self):
        """Start the MCP server process."""
        try:
            # Start the MCP server as a subprocess
            self.server_process = subprocess.Popen(
                ["python", self.server_script],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            logger.info("MCP server started")
        except Exception as e:
            logger.error(f"Failed to start MCP server: {e}")
            raise
    
    async def stop_server(self):
        """Stop the MCP server process."""
        if self.server_process:
            self.server_process.terminate()
            self.server_process.wait()
            logger.info("MCP server stopped")
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on the MCP server."""
        try:
            # Create MCP request
            request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            }
            
            # Send request to server
            request_json = json.dumps(request) + "\n"
            self.server_process.stdin.write(request_json)
            self.server_process.stdin.flush()
            
            # Read response
            response_line = self.server_process.stdout.readline()
            if response_line:
                response = json.loads(response_line.strip())
                if "result" in response:
                    return response["result"]
                elif "error" in response:
                    return {"error": response["error"]}
            
            return {"error": "No response from server"}
            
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
            "timeframe": timeframe
        })
        return result if isinstance(result, list) else [result]
    
    async def get_market_breadth(self) -> Dict[str, Any]:
        """Get market breadth indicators using MCP."""
        return await self.call_tool("get_market_breadth", {})
    
    async def get_options_flow(self) -> Dict[str, Any]:
        """Get options flow data using MCP."""
        return await self.call_tool("get_options_flow", {})
    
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
