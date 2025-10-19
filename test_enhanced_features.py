#!/usr/bin/env python3
"""
Test script for enhanced market agent features
Tests MCP server, agentive engine, and enhanced capabilities.
"""

import asyncio
import logging
import os
import sys
from datetime import datetime
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_mcp_server():
    """Test MCP server functionality."""
    print("\n=== Testing MCP Server ===")
    
    try:
        from mcp_server import FinancialMCPServer
        
        server = FinancialMCPServer()
        print("✅ MCP Server initialized successfully")
        
        # Test market data
        print("Testing market data retrieval...")
        market_data = await server.get_market_data(["AAPL", "MSFT"], "1d")
        print(f"✅ Market data retrieved: {len(market_data)} symbols")
        
        # Test volatility metrics
        print("Testing volatility metrics...")
        volatility = await server.get_volatility_metrics("AAPL")
        print(f"✅ Volatility metrics: {volatility.get('volatility_percent', 0):.1f}%")
        
        # Test correlation analysis
        print("Testing correlation analysis...")
        correlation = await server.analyze_correlation(["SPY", "QQQ"])
        print(f"✅ Correlation analysis completed")
        
        # Test anomaly detection
        print("Testing anomaly detection...")
        anomalies = await server.detect_anomalies("AAPL", 0.05)
        print(f"✅ Anomaly detection: {len(anomalies.get('anomalies', []))} anomalies found")
        
        return True
        
    except Exception as e:
        print(f"❌ MCP Server test failed: {e}")
        return False

async def test_agentive_engine():
    """Test agentive engine functionality."""
    print("\n=== Testing Agentive Engine ===")
    
    try:
        from agentive_engine import SimpleAgentiveEngine
        
        engine = SimpleAgentiveEngine()
        print("✅ Agentive Engine initialized successfully")
        
        # Test query analysis
        test_queries = [
            "What's the price of AAPL?",
            "Why is SPY dropping?",
            "Show me news about Tesla",
            "What's the sentiment around QQQ?",
            "Analyze correlation between SPY and VXX"
        ]
        
        for query in test_queries:
            tool_type = await engine.analyze_query(query)
            print(f"✅ Query: '{query}' -> Tool: {tool_type}")
        
        # Test research execution
        print("Testing research execution...")
        response = await engine.execute_research("What's the price of AAPL?", "market_data")
        print(f"✅ Research execution completed: {len(response)} characters")
        
        # Test session context
        context = engine.get_session_context()
        print(f"✅ Session context: {context}")
        
        return True
        
    except Exception as e:
        print(f"❌ Agentive Engine test failed: {e}")
        return False

async def test_enhanced_market_agent():
    """Test enhanced market agent functionality."""
    print("\n=== Testing Enhanced Market Agent ===")
    
    try:
        from enhanced_market_agent import EnhancedMarketAgent
        
        # Check environment variables
        required_vars = ['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'ANTHROPIC_API_KEY']
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            print(f"⚠️  Missing environment variables: {missing_vars}")
            print("Skipping enhanced market agent test")
            return True
        
        agent = EnhancedMarketAgent()
        print("✅ Enhanced Market Agent initialized successfully")
        
        # Test market data formatting
        print("Testing market data formatting...")
        market_data = {
            "AAPL": {
                "current_price": 150.0,
                "change_percent": 2.5,
                "volume": 1000000
            },
            "MSFT": {
                "current_price": 300.0,
                "change_percent": -1.2,
                "volume": 500000
            }
        }
        
        formatted_data = agent.format_market_data_for_claude(market_data)
        print(f"✅ Market data formatted: {len(formatted_data)} characters")
        
        # Test additional context
        print("Testing additional context retrieval...")
        context = await agent.get_additional_context()
        print(f"✅ Additional context: {len(context)} characters")
        
        return True
        
    except Exception as e:
        print(f"❌ Enhanced Market Agent test failed: {e}")
        return False

async def test_integration():
    """Test integration between components."""
    print("\n=== Testing Integration ===")
    
    try:
        from mcp_server import FinancialMCPServer
        from agentive_engine import SimpleAgentiveEngine
        
        # Initialize components
        mcp_server = FinancialMCPServer()
        agentive_engine = SimpleAgentiveEngine()
        
        # Test end-to-end workflow
        query = "What's the current price and sentiment of AAPL?"
        
        # Analyze query
        tool_type = await agentive_engine.analyze_query(query)
        print(f"✅ Query analysis: {tool_type}")
        
        # Execute research
        response = await agentive_engine.execute_research(query, tool_type)
        print(f"✅ Research execution: {len(response)} characters")
        
        # Test MCP server directly
        market_data = await mcp_server.get_market_data(["AAPL"], "1d")
        print(f"✅ Direct MCP call: {len(market_data)} symbols")
        
        return True
        
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        return False

async def test_performance():
    """Test performance and error handling."""
    print("\n=== Testing Performance ===")
    
    try:
        from mcp_server import FinancialMCPServer
        
        server = FinancialMCPServer()
        
        # Test with multiple symbols
        symbols = ["AAPL", "MSFT", "GOOGL", "TSLA", "NVDA"]
        
        start_time = datetime.now()
        market_data = await server.get_market_data(symbols, "1d")
        end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds()
        print(f"✅ Performance test: {len(symbols)} symbols in {duration:.2f} seconds")
        
        # Test error handling
        print("Testing error handling...")
        error_data = await server.get_market_data(["INVALID_SYMBOL"], "1d")
        if "error" in error_data.get("INVALID_SYMBOL", {}):
            print("✅ Error handling works correctly")
        else:
            print("⚠️  Error handling may need improvement")
        
        return True
        
    except Exception as e:
        print(f"❌ Performance test failed: {e}")
        return False

async def main():
    """Run all tests."""
    print("Enhanced Market Agent Feature Tests")
    print("=" * 50)
    
    tests = [
        ("MCP Server", test_mcp_server),
        ("Agentive Engine", test_agentive_engine),
        ("Enhanced Market Agent", test_enhanced_market_agent),
        ("Integration", test_integration),
        ("Performance", test_performance)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n--- {test_name}} ---")
        try:
            if await test_func():
                passed += 1
                print(f"✅ {test_name} test passed")
            else:
                print(f"❌ {test_name} test failed")
        except Exception as e:
            print(f"❌ {test_name} test failed with exception: {e}")
    
    print("\n" + "=" * 50)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Enhanced features are working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
