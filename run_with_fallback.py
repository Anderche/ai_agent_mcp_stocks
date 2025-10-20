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
        print("Railway isn't injecting service variables properly.")
        print("Try: 1) Redeploy your service, or 2) Delete and re-add one variable")
        print("For now, running a simple test...")
        
        # Just test that the app can start without the variables
        print("\n=== Testing app startup (without variables) ===")
        try:
            import market_agent
            print("✅ Market agent module imported successfully")
            print("✅ All dependencies are working")
            print("❌ Just need Railway to inject the environment variables")
            
            # Keep the container running but idle to prevent restart loops
            print("\n=== Keeping container alive (waiting for environment variables) ===")
            print("Container will stay running but idle until environment variables are set.")
            print("Please add the missing environment variables in Railway dashboard.")
            
            # Sleep indefinitely to keep container alive
            import time
            while True:
                time.sleep(60)  # Sleep for 1 minute and check again
                print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Still waiting for environment variables...")
                
        except Exception as e:
            print(f"❌ Error: {e}")
            # Still keep container alive to prevent restart loops
            import time
            time.sleep(3600)  # Sleep for 1 hour if there's an error
        
        return True  # Return True to prevent restart loops
    
    print("✅ All variables are present, starting market agent...")
    
    # Import and run the market agent
    try:
        import asyncio
        agent_mode = os.getenv('AGENT_MODE', 'standard')
        print(f"🔍 DEBUG: AGENT_MODE detected as: '{agent_mode}' (v2.0)")
        
        if agent_mode == 'enhanced':
            try:
                import os
                print(f"🔍 DEBUG: Current directory: {os.getcwd()}")
                print(f"🔍 DEBUG: Files in directory: {os.listdir('.')}")
                if 'enhanced_market_agent.py' in os.listdir('.'):
                    print("✅ enhanced_market_agent.py found in directory")
                else:
                    print("❌ enhanced_market_agent.py NOT found in directory")
                
                from enhanced_market_agent import main as market_main
                print("🚀 Using Enhanced Market Agent with MCP integration")
            except ImportError as e:
                print(f"❌ Import error: {e}")
                print("🔄 Falling back to standard market agent")
                from market_agent import main as market_main
                print("📊 Using Standard Market Agent (fallback)")
        else:
            from market_agent import main as market_main
            print("📊 Using Standard Market Agent")
            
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
