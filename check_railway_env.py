#!/usr/bin/env python3
"""
Railway Environment Variable Checker
This script helps debug Railway environment variable injection issues.
"""

import os
import sys
from datetime import datetime

def check_environment_variables():
    """Check and display all environment variables related to the market agent."""
    
    print("=== Railway Environment Variable Checker ===")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Python version: {sys.version}")
    print(f"Platform: {sys.platform}")
    print()
    
    # Check required variables
    required_vars = {
        'TELEGRAM_BOT_TOKEN': 'Telegram bot token for notifications',
        'TELEGRAM_CHAT_ID': 'Telegram chat ID for notifications',
        'ANTHROPIC_API_KEY': 'Anthropic API key for AI responses'
    }
    
    print("=== Required Environment Variables ===")
    missing_vars = []
    present_vars = []
    
    for var, description in required_vars.items():
        value = os.getenv(var)
        if value:
            # Mask sensitive values
            masked_value = value[:8] + "..." + value[-4:] if len(value) > 12 else "***"
            print(f"✅ {var}: {masked_value}")
            present_vars.append(var)
        else:
            print(f"❌ {var}: Not set")
            missing_vars.append(var)
    
    print()
    print(f"Present: {len(present_vars)}/{len(required_vars)}")
    print(f"Missing: {missing_vars}")
    print()
    
    # Check Railway-specific environment variables
    railway_vars = [
        'RAILWAY_ENVIRONMENT',
        'RAILWAY_PROJECT_ID',
        'RAILWAY_SERVICE_ID',
        'RAILWAY_DEPLOYMENT_ID',
        'PORT'
    ]
    
    print("=== Railway Environment Variables ===")
    for var in railway_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: {value}")
        else:
            print(f"❌ {var}: Not set")
    
    print()
    
    # Check all environment variables (for debugging)
    print("=== All Environment Variables (for debugging) ===")
    all_env_vars = dict(os.environ)
    
    # Filter for relevant variables
    relevant_vars = {}
    for key, value in all_env_vars.items():
        if any(keyword in key.upper() for keyword in ['TELEGRAM', 'ANTHROPIC', 'RAILWAY', 'PORT', 'API']):
            relevant_vars[key] = value
    
    if relevant_vars:
        for key, value in sorted(relevant_vars.items()):
            # Mask sensitive values
            if any(sensitive in key.upper() for sensitive in ['TOKEN', 'KEY', 'SECRET', 'PASSWORD']):
                masked_value = value[:8] + "..." + value[-4:] if len(value) > 12 else "***"
                print(f"{key}: {masked_value}")
            else:
                print(f"{key}: {value}")
    else:
        print("No relevant environment variables found.")
    
    print()
    
    # Summary
    if missing_vars:
        print("=== Summary ===")
        print("❌ Missing required environment variables!")
        print("To fix this:")
        print("1. Go to your Railway project dashboard")
        print("2. Navigate to Variables tab")
        print("3. Add the missing variables:")
        for var in missing_vars:
            print(f"   - {var}")
        print("4. Redeploy your service")
        return False
    else:
        print("=== Summary ===")
        print("✅ All required environment variables are present!")
        return True

if __name__ == "__main__":
    success = check_environment_variables()
    sys.exit(0 if success else 1)
