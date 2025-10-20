#!/usr/bin/env python3
"""
Simple script to check environment variables
"""

import os
import sys

def main():
    print("=== Environment Variables Check ===")
    print(f"Python version: {sys.version}")
    print(f"Current working directory: {os.getcwd()}")
    
    required_vars = ['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'ANTHROPIC_API_KEY']
    optional_vars = ['TIMEZONE', 'EXTRA_TICKERS', 'NEWS_API_KEY', 'FRED_API_KEY']
    
    print(f"\nTotal environment variables: {len(os.environ)}")
    
    print("\nRequired variables:")
    missing_count = 0
    for var in required_vars:
        value = os.getenv(var)
        if value:
            print(f"✓ {var}: {value[:8]}...")
        else:
            print(f"✗ {var}: NOT SET")
            missing_count += 1
    
    print("\nOptional variables:")
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            print(f"✓ {var}: {value}")
        else:
            print(f"- {var}: Not set (using default)")
    
    print("\nAll environment variables (filtered):")
    for key, value in os.environ.items():
        if any(req in key.upper() for req in ['TELEGRAM', 'ANTHROPIC', 'TIMEZONE', 'TICKER', 'RAILWAY', 'NEWS', 'FRED']):
            print(f"{key}: {value[:20]}...")
    
    print(f"\nMissing required variables: {missing_count}")
    
    if missing_count > 0:
        print("\n❌ Environment variables are missing!")
        print("Please check your Railway service variables in the dashboard.")
        sys.exit(1)
    else:
        print("\n✅ All required environment variables are present!")
        sys.exit(0)

if __name__ == "__main__":
    main()
