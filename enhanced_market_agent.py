#!/usr/bin/env python3
"""
Enhanced Market Agent with MCP Integration
Implements autonomous market research using Claude MCP and agentive capabilities.
"""

import os
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json

import yfinance as yf
import pandas as pd
import pytz
import requests
from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from telegram.error import TelegramError
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv
import pandas_market_calendars as mcal

# Import our MCP components
from mcp_client import FinancialMCPClient
from agentive_engine import SimpleAgentiveEngine

# Load environment variables
if os.path.exists('.env'):
    load_dotenv(override=False)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('enhanced_market_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EnhancedMarketAgent:
    """Enhanced market agent with MCP integration and agentive capabilities."""
    
    def __init__(self):
        """Initialize the enhanced market agent."""
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.anthropic_api_key = os.getenv('ANTHROPIC_API_KEY')
        self.timezone = pytz.timezone(os.getenv('TIMEZONE', 'US/Eastern'))
        
        # Validate required environment variables
        if not all([self.telegram_token, self.telegram_chat_id, self.anthropic_api_key]):
            raise ValueError("Missing required environment variables. Check TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, and ANTHROPIC_API_KEY")
        
        # Initialize components
        self.telegram_bot = Bot(token=self.telegram_token)
        self.application = Application.builder().token(self.telegram_token).build()
        self.scheduler = AsyncIOScheduler(timezone=self.timezone)
        
        # Initialize MCP components
        self.mcp_client = FinancialMCPClient()
        self.agentive_engine = SimpleAgentiveEngine()
        
        # Core tickers
        self.core_tickers = ['SPY', 'QQQ', 'VXX', 'SVXY']
        extra_tickers = os.getenv('EXTRA_TICKERS', '')
        self.additional_tickers = [ticker.strip() for ticker in extra_tickers.split(',') if ticker.strip()]
        self.all_tickers = self.core_tickers + self.additional_tickers
        
        # Market calendar
        self.market_calendar = mcal.get_calendar('XNYS')
        
        # Session management
        self.user_sessions = {}
        
        logger.info(f"Enhanced Market Agent initialized with {len(self.all_tickers)} tickers")
        logger.info("MCP Server and Agentive Engine ready")

    def is_trading_day(self, date: datetime) -> bool:
        """Check if the given date is a U.S. trading day."""
        try:
            schedule = self.market_calendar.schedule(start_date=date.date(), end_date=date.date())
            return not schedule.empty
        except Exception as e:
            logger.error(f"Error checking trading day: {e}")
            return False

    def get_market_session(self, now: datetime) -> str:
        """Determine current market session based on time."""
        market_open = now.replace(hour=9, minute=30, second=0, microsecond=0)
        market_close = now.replace(hour=16, minute=0, second=0, microsecond=0)
        
        if now < market_open:
            return "pre"
        elif market_open <= now <= market_close:
            return "regular"
        else:
            return "post"

    async def handle_natural_language_query(self, update: Update, context) -> None:
        """Handle natural language queries using the agentive engine."""
        try:
            # Check if message is from authorized chat
            if str(update.effective_chat.id) != self.telegram_chat_id:
                await update.message.reply_text("Unauthorized access.")
                return
            
            query = update.message.text
            user_id = str(update.effective_user.id)
            
            # Send acknowledgment
            await update.message.reply_text("🤖 Analyzing your query...")
            
            # Analyze query and determine tool type
            tool_type = await self.agentive_engine.analyze_query(query)
            
            # Execute research using agentive engine
            response = await self.agentive_engine.execute_research(query, tool_type)
            
            # Send response
            await update.message.reply_text(response, parse_mode='Markdown')
            
            logger.info(f"Processed query from user {user_id}: {query[:50]}...")
            
        except Exception as e:
            logger.error(f"Error handling natural language query: {e}")
            try:
                await update.message.reply_text(f"❌ Error processing query: {str(e)}")
            except:
                pass

    async def handle_now_command(self, update: Update, context) -> None:
        """Handle /now command for immediate market summary."""
        try:
            # Check if message is from authorized chat
            if str(update.effective_chat.id) != self.telegram_chat_id:
                await update.message.reply_text("Unauthorized access.")
                return
            
            # Send acknowledgment
            await update.message.reply_text("📊 Generating market summary...")
            
            # Determine session
            now = datetime.now(self.timezone)
            session = self.get_market_session(now)
            
            # Create market summary
            await self.create_market_summary(session)
            
        except Exception as e:
            logger.error(f"Error handling /now command: {e}")
            try:
                await update.message.reply_text(f"Error generating summary: {str(e)}")
            except:
                pass

    async def handle_help_command(self, update: Update, context) -> None:
        """Handle /help command."""
        help_text = """
🤖 **Enhanced Market Agent Commands**

**Basic Commands:**
• `/now` - Get current market summary
• `/help` - Show this help message

**Natural Language Queries:**
• "What's the price of AAPL?"
• "Why is SPY dropping today?"
• "Show me news about Tesla"
• "What's the sentiment around QQQ?"
• "Analyze correlation between SPY and VXX"
• "What's the volatility of NVDA?"
• "Show me economic calendar"

**Features:**
• Real-time market data
• News analysis
• Sentiment analysis
• Correlation analysis
• Volatility metrics
• Economic calendar
• Autonomous research capabilities

Just ask me anything about the markets! 🚀
        """
        
        await update.message.reply_text(help_text, parse_mode='Markdown')

    async def create_market_summary(self, session: str) -> None:
        """Create and send a complete market summary using MCP tools."""
        try:
            now = datetime.now(self.timezone)
            timestamp = now.strftime('%Y-%m-%d %H:%M ET')
            
            # Check if it's a trading day
            if not self.is_trading_day(now):
                logger.info(f"Skipping summary - not a trading day: {now.date()}")
                return
            
            logger.info(f"Creating {session} market summary at {timestamp}")
            
            # Use MCP client to get market data
            market_data = await self.mcp_client.get_market_data(self.all_tickers, "1d")
            
            # Generate AI summary using Claude
            ai_summary = await self.generate_enhanced_summary(market_data, session, now)
            
            # Format final message
            header = f"📊 **Enhanced Market {session.title()} Summary** - {timestamp}"
            message = f"{header}\n\n{ai_summary}"
            
            # Send to Telegram
            success = await self.send_telegram_message(message)
            
            if success:
                logger.info(f"Successfully sent {session} market summary")
            else:
                logger.error(f"Failed to send {session} market summary")
                
        except Exception as e:
            logger.error(f"Error creating market summary: {e}")

    async def generate_enhanced_summary(self, market_data: Dict, session: str, timestamp: datetime) -> str:
        """Generate enhanced AI summary using Claude with MCP data."""
        try:
            # Format market data for Claude
            market_table = self.format_market_data_for_claude(market_data)
            
            # Get additional context using MCP tools
            additional_context = await self.get_additional_context()
            
            # Determine prompt based on session
            if session == "pre":
                context = "market opening setup"
                tone = "preparing for the trading day"
            elif session == "regular":
                context = "intraday market update"
                tone = "current market conditions"
            else:
                context = "market closing wrap-up"
                tone = "end-of-day market performance"
            
            prompt = f"""You are an advanced financial analyst with access to real-time market data and autonomous research capabilities.

**Current Market Data:**
{market_table}

**Additional Context:**
{additional_context}

**Analysis Request:** {context} at {timestamp.strftime('%Y-%m-%d %H:%M ET')}

Please provide a comprehensive, professional analysis (≤10 lines) focusing on:

1. **Key Index Movements**: SPY (S&P 500), QQQ (NASDAQ), VXX (VIX), SVXY (Short VIX)
2. **Notable Patterns**: Significant changes, trends, or anomalies
3. **Market Sentiment**: Overall market mood and key drivers
4. **Risk Assessment**: Volatility and risk indicators
5. **Clear Takeaway**: One actionable insight

**Tone**: {tone}. Be factual, data-driven, and provide actionable insights. Use your autonomous research capabilities to provide deeper analysis."""

            # Use Claude API
            headers = {
                "x-api-key": self.anthropic_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }
            
            data = {
                "model": "claude-3-5-sonnet-20241022",
                "max_tokens": 800,
                "messages": [{"role": "user", "content": prompt}]
            }
            
            response = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('content') and len(result['content']) > 0:
                    return result['content'][0]['text'].strip()
                else:
                    logger.error("No content in Anthropic response")
                    return "Market data retrieved but AI analysis unavailable."
            else:
                logger.error(f"Anthropic API error: HTTP {response.status_code}")
                return f"Market data retrieved but AI analysis unavailable. API error: {response.status_code}"
            
        except Exception as e:
            logger.error(f"Error generating enhanced summary: {e}")
            return f"Market data retrieved but AI analysis unavailable. Error: {str(e)}"

    def format_market_data_for_claude(self, market_data: Dict) -> str:
        """Format market data for Claude analysis."""
        lines = []
        lines.append("| Symbol | Price | Change | Volume |")
        lines.append("|--------|-------|--------|--------|")
        
        for symbol, data in market_data.items():
            if "error" in data:
                lines.append(f"| {symbol} | ERROR | - | - |")
                continue
            
            price = data.get("current_price", 0)
            change = data.get("change_percent", 0)
            volume = data.get("volume", 0)
            change_str = f"+{change:.2f}%" if change >= 0 else f"{change:.2f}%"
            
            lines.append(f"| {symbol} | ${price:.2f} | {change_str} | {volume:,} |")
        
        return "\n".join(lines)

    async def get_additional_context(self) -> str:
        """Get additional context using MCP tools."""
        try:
            context_parts = []
            
            # Get VIX data
            vix_data = await self.mcp_client.get_volatility_metrics("^VIX")
            if "error" not in vix_data:
                vix_level = vix_data.get("volatility_percent", 0)
                context_parts.append(f"VIX Level: {vix_level:.1f}%")
            
            # Get recent news
            news_data = await self.mcp_client.search_financial_news("market", "24h")
            if news_data and "error" not in news_data[0]:
                context_parts.append(f"Recent News: {len(news_data)} articles")
            
            # Get sentiment for SPY
            sentiment_data = await self.mcp_client.get_social_sentiment("SPY")
            if "error" not in sentiment_data:
                sentiment = sentiment_data.get("sentiment", "neutral")
                confidence = sentiment_data.get("confidence", 0.5)
                context_parts.append(f"Market Sentiment: {sentiment} ({confidence:.1%} confidence)")
            
            return "\n".join(context_parts) if context_parts else "No additional context available"
            
        except Exception as e:
            logger.error(f"Error getting additional context: {e}")
            return "Additional context unavailable"

    async def send_telegram_message(self, message: str) -> bool:
        """Send message to Telegram with retry logic."""
        max_retries = 3
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                await self.telegram_bot.send_message(
                    chat_id=self.telegram_chat_id,
                    text=message,
                    parse_mode='Markdown',
                    disable_web_page_preview=True
                )
                logger.info("Telegram message sent successfully")
                return True
                
            except TelegramError as e:
                logger.warning(f"Telegram send attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay * (attempt + 1))
                else:
                    logger.error(f"Failed to send Telegram message after {max_retries} attempts")
                    return False
            except Exception as e:
                logger.error(f"Unexpected error sending Telegram message: {e}")
                return False
        
        return False

    def setup_scheduler(self) -> None:
        """Set up the scheduling system."""
        # Market open at 9:33 ET
        self.scheduler.add_job(
            self.market_open_summary,
            trigger=CronTrigger(hour=9, minute=33, timezone=self.timezone),
            id='market_open',
            name='Market Open Summary',
            replace_existing=True
        )
        
        # Mid-morning update at 9:45 ET
        self.scheduler.add_job(
            self.mid_morning_summary,
            trigger=CronTrigger(hour=9, minute=45, timezone=self.timezone),
            id='mid_morning',
            name='Mid-Morning Update',
            replace_existing=True
        )
        
        # Midday update at 11:11 ET
        self.scheduler.add_job(
            self.midday_summary,
            trigger=CronTrigger(hour=11, minute=11, timezone=self.timezone),
            id='midday',
            name='Midday Update',
            replace_existing=True
        )
        
        # Market close at 15:59 ET
        self.scheduler.add_job(
            self.market_close_summary,
            trigger=CronTrigger(hour=15, minute=59, timezone=self.timezone),
            id='market_close',
            name='Market Close Summary',
            replace_existing=True
        )
        
        logger.info("Enhanced scheduler configured for 9:33 ET, 9:45 ET, 11:11 ET, and 15:59 ET")
        
        # Add command handlers
        self.application.add_handler(CommandHandler("now", self.handle_now_command))
        self.application.add_handler(CommandHandler("help", self.handle_help_command))
        
        # Add natural language message handler
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_natural_language_query))

    async def market_open_summary(self) -> None:
        """Trigger market open summary."""
        await self.create_market_summary("pre")

    async def market_close_summary(self) -> None:
        """Trigger market close summary."""
        await self.create_market_summary("post")

    async def mid_morning_summary(self) -> None:
        """Trigger mid-morning summary."""
        await self.create_market_summary("regular")

    async def midday_summary(self) -> None:
        """Trigger midday summary."""
        await self.create_market_summary("regular")

    async def start(self) -> None:
        """Start the enhanced market agent."""
        try:
            logger.info("Starting Enhanced Market Agent...")
            
            # Setup scheduler
            self.setup_scheduler()
            
            # Start scheduler
            self.scheduler.start()
            logger.info("Enhanced scheduler started")
            
            # Start Telegram bot
            await self.application.initialize()
            await self.application.start()
            await self.application.updater.start_polling()
            logger.info("Enhanced Telegram bot started with natural language processing")
            
            # Check if we should send an intraday snapshot
            now = datetime.now(self.timezone)
            session = self.get_market_session(now)
            if session == "regular":
                await self.create_market_summary("regular")
            
            # Keep running
            logger.info("Enhanced Market Agent is running. Press Ctrl+C to stop.")
            while True:
                await asyncio.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            logger.info("Received interrupt signal, shutting down...")
        except Exception as e:
            logger.error(f"Unexpected error in main loop: {e}")
        finally:
            # Shutdown Telegram bot
            if hasattr(self, 'application'):
                await self.application.stop()
                await self.application.shutdown()
            
            self.scheduler.shutdown()
            logger.info("Enhanced Market Agent stopped")

async def main():
    """Main entry point."""
    try:
        logger.info("Starting Enhanced Market Agent initialization...")
        
        # Check environment variables first
        required_vars = ['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'ANTHROPIC_API_KEY']
        missing_vars = []
        
        logger.info("Checking environment variables...")
        for var in required_vars:
            value = os.getenv(var)
            if not value:
                missing_vars.append(var)
                logger.error(f"Missing: {var}")
            else:
                # Show first few characters for verification
                logger.info(f"Found: {var} = {value[:8]}...")
        
        if missing_vars:
            logger.error(f"Missing required environment variables: {missing_vars}")
            logger.error("Please check your Railway environment variables in the dashboard")
            raise ValueError(f"Missing environment variables: {missing_vars}")
        
        logger.info("Environment variables validated successfully")
        
        agent = EnhancedMarketAgent()
        logger.info("Enhanced Market Agent created successfully")
        
        await agent.start()
    except Exception as e:
        logger.error(f"Failed to start Enhanced Market Agent: {e}")
        logger.error(f"Exception type: {type(e).__name__}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
