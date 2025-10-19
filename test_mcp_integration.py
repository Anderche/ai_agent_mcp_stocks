#!/usr/bin/env python3
"""
Test script for MCP integration
Tests the official MCP framework integration.
"""

import asyncio
import logging
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_mcp_server():
    """Test the MCP server directly."""
    print("\n=== Testing MCP Server ===")
    
    try:
        from mcp_server import FinancialMCPServer
        
        server = FinancialMCPServer()
        print("✅ MCP Server initialized with official framework")
        
        # Test market data
        print("Testing market data...")
        market_data = await server.get_market_data(["AAPL", "MSFT"], "1d")
        print(f"✅ Market data retrieved: {len(market_data)} symbols")
        
        # Test volatility
        print("Testing volatility metrics...")
        volatility = await server.get_volatility_metrics("AAPL")
        print(f"✅ Volatility metrics: {volatility.get('volatility_percent', 0):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"❌ MCP Server test failed: {e}")
        return False

async def test_mcp_client():
    """Test the MCP client."""
    print("\n=== Testing MCP Client ===")
    
    try:
        from mcp_client import FinancialMCPClient
        
        client = FinancialMCPClient()
        print("✅ MCP Client initialized")
        
        # Start server
        await client.start_server()
        print("✅ MCP Server started")
        
        # Test market data
        print("Testing market data via client...")
        market_data = await client.get_market_data(["AAPL", "MSFT"], "1d")
        print(f"✅ Market data via client: {len(market_data)} symbols")
        
        # Test volatility
        print("Testing volatility via client...")
        volatility = await client.get_volatility_metrics("AAPL")
        print(f"✅ Volatility via client: {volatility.get('volatility_percent', 0):.1f}%")
        
        # Stop server
        await client.stop_server()
        print("✅ MCP Server stopped")
        
        return True
        
    except Exception as e:
        print(f"❌ MCP Client test failed: {e}")
        return False

async def test_enhanced_agent():
    """Test the enhanced market agent with MCP."""
    print("\n=== Testing Enhanced Market Agent ===")
    
    try:
        from enhanced_market_agent import EnhancedMarketAgent
        
        agent = EnhancedMarketAgent()
        print("✅ Enhanced Market Agent initialized with MCP")
        
        # Test market data formatting
        print("Testing market data formatting...")
        sample_data = {
            "AAPL": {"current_price": 150.25, "change_percent": 2.5, "volume": 1000000},
            "MSFT": {"current_price": 300.50, "change_percent": -1.2, "volume": 500000}
        }
        
        formatted_data = agent.format_market_data_for_claude(sample_data)
        print(f"✅ Market data formatted: {len(formatted_data)} characters")
        
        return True
        
    except Exception as e:
        print(f"❌ Enhanced Market Agent test failed: {e}")
        return False

async def test_agentive_engine():
    """Test the agentive engine with MCP."""
    print("\n=== Testing Agentive Engine ===")
    
    try:
        from agentive_engine import SimpleAgentiveEngine
        
        engine = SimpleAgentiveEngine()
        print("✅ Agentive Engine initialized with MCP")
        
        # Test query analysis
        print("Testing query analysis...")
        tool_type = await engine.analyze_query("What's the price of AAPL?")
        print(f"✅ Query analysis: {tool_type}")
        
        # Test session context
        context = engine.get_session_context()
        print(f"✅ Session context: {context}")
        
        return True
        
    except Exception as e:
        print(f"❌ Agentive Engine test failed: {e}")
        return False

async def main():
    """Run all MCP integration tests."""
    print("🚀 MCP INTEGRATION TESTS")
    print("=" * 50)
    print("Testing official MCP framework integration")
    print("=" * 50)
    
    tests = [
        ("MCP Server", test_mcp_server),
        ("MCP Client", test_mcp_client),
        ("Enhanced Market Agent", test_enhanced_agent),
        ("Agentive Engine", test_agentive_engine)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if await test_func():
                passed += 1
                print(f"✅ {test_name} test passed")
            else:
                print(f"❌ {test_name} test failed")
        except Exception as e:
            print(f"❌ {test_name} test failed with exception: {e}")
    
    print("\n" + "=" * 50)
    print(f"MCP INTEGRATION RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL MCP INTEGRATION TESTS PASSED!")
        print("\nThe system now uses the official MCP framework:")
        print("✅ MCP Server with official framework")
        print("✅ MCP Client for tool calling")
        print("✅ Enhanced Market Agent with MCP")
        print("✅ Agentive Engine with MCP")
        
        print("\n🚀 Ready for production with official MCP!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    import sys
    sys.exit(asyncio.run(main()))
