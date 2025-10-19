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

sys.exit(0)
