#!/usr/bin/env python3
"""
Simple script to check environment variables
"""

import os

def main():
    print("=== Environment Variables Check ===")
    
    required_vars = ['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'ANTHROPIC_API_KEY']
    optional_vars = ['TIMEZONE', 'EXTRA_TICKERS']
    
    print("\nRequired variables:")
    for var in required_vars:
        value = os.getenv(var)
        if value:
            print(f"✓ {var}: {value[:8]}...")
        else:
            print(f"✗ {var}: NOT SET")
    
    print("\nOptional variables:")
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            print(f"✓ {var}: {value}")
        else:
            print(f"- {var}: Not set (using default)")
    
    print("\nAll environment variables:")
    for key, value in os.environ.items():
        if any(req in key for req in ['TELEGRAM', 'ANTHROPIC', 'TIMEZONE', 'TICKER']):
            print(f"{key}: {value[:20]}...")

if __name__ == "__main__":
    main()
