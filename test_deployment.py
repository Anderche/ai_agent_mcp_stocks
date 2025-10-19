#!/usr/bin/env python3
"""
Simple test script to verify deployment environment
"""

import os
import sys
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_environment():
    """Test environment variables and basic imports."""
    logger.info("Testing deployment environment...")
    
    # Check environment variables
    required_vars = ['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'ANTHROPIC_API_KEY']
    missing_vars = []
    
    for var in required_vars:
        value = os.getenv(var)
        if not value:
            missing_vars.append(var)
            logger.error(f"Missing: {var}")
        else:
            # Show first few characters for verification
            logger.info(f"Found: {var} = {value[:8]}...")
    
    if missing_vars:
        logger.error(f"Missing required variables: {missing_vars}")
        return False
    
    # Test imports
    try:
        logger.info("Testing imports...")
        import yfinance as yf
        logger.info("✓ yfinance imported successfully")
        
        import pandas as pd
        logger.info("✓ pandas imported successfully")
        
        import numpy as np
        logger.info("✓ numpy imported successfully")
        
        from telegram import Bot
        logger.info("✓ telegram imported successfully")
        
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        logger.info("✓ APScheduler imported successfully")
        
        import requests
        logger.info("✓ requests imported successfully")
        
    except Exception as e:
        logger.error(f"Import error: {e}")
        return False
    
    # Test basic functionality
    try:
        logger.info("Testing basic functionality...")
        
        # Test yfinance
        stock = yf.Ticker("^SPX")
        info = stock.info
        logger.info("✓ yfinance data fetch successful")
        
        # Test telegram bot creation
        bot = Bot(token=os.getenv('TELEGRAM_BOT_TOKEN'))
        logger.info("✓ Telegram bot created successfully")
        
    except Exception as e:
        logger.error(f"Functionality test error: {e}")
        return False
    
    logger.info("✓ All tests passed!")
    return True

if __name__ == "__main__":
    success = test_environment()
    sys.exit(0 if success else 1)
