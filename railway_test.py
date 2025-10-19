#!/usr/bin/env python3
"""
Test Railway environment variable loading
"""

import os
import sys

print("=== Railway Environment Test ===")
print(f"Python: {sys.version}")
print(f"Working dir: {os.getcwd()}")
print(f"Total env vars: {len(os.environ)}")

print("\n=== All Environment Variables ===")
for key, value in sorted(os.environ.items()):
    print(f"{key}={value}")

print("\n=== Required Variables Check ===")
required = ['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'ANTHROPIC_API_KEY']
for var in required:
    value = os.getenv(var)
    print(f"{var}: {'SET' if value else 'NOT SET'}")
    if value:
        print(f"  Value: {value[:20]}...")

print("\n=== Railway System Variables ===")
railway_vars = [k for k in os.environ.keys() if k.startswith('RAILWAY_')]
for var in railway_vars:
    print(f"{var}: {os.getenv(var)}")

print("\n=== Service Variables Check ===")
service_vars = ['ANTHROPIC_API_KEY', 'TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'TIMEZONE']
for var in service_vars:
    value = os.getenv(var)
    print(f"{var}: {'SET' if value else 'NOT SET'}")
    if value:
        print(f"  Value: {value[:20]}...")

# If variables are missing, try to continue anyway for testing
if not all(os.getenv(var) for var in required):
    print("\n❌ Some required variables are missing!")
    print("This might be a Railway configuration issue.")
    print("Continuing anyway to test the app...")
    
    # Try to run the main app anyway to see what happens
    print("\n=== Attempting to run main app ===")
    try:
        import market_agent
        print("Market agent module imported successfully")
    except Exception as e:
        print(f"Error importing market agent: {e}")
else:
    print("\n✅ All required variables are present!")

sys.exit(0)
