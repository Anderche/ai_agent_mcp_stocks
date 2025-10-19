#!/usr/bin/env python3
"""
Run the market agent with fallback environment variable handling
"""

import os
import sys

def main():
    print("=== Market Agent with Fallback ===")
    
    # Check if variables are set
    required_vars = ['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'ANTHROPIC_API_KEY']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"Missing variables: {missing_vars}")
        print("This suggests Railway isn't injecting service variables properly.")
        print("Please check your Railway service configuration.")
        print("\nTroubleshooting steps:")
        print("1. Go to your Railway service dashboard")
        print("2. Check the 'Variables' tab")
        print("3. Ensure variables are set at SERVICE level (not just project level)")
        print("4. Make sure variable names match exactly:")
        print("   - TELEGRAM_BOT_TOKEN")
        print("   - TELEGRAM_CHAT_ID") 
        print("   - ANTHROPIC_API_KEY")
        print("   - TIMEZONE")
        return False
    
    print("✅ All variables are present, starting market agent...")
    
    # Import and run the market agent
    try:
        import asyncio
        from market_agent import main as market_main
        asyncio.run(market_main())
    except Exception as e:
        print(f"Error running market agent: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
