#!/usr/bin/env python3
"""
Telegram + Yahoo Finance + Claude MCP Agent
Automated market summaries for major indexes with scheduled Telegram delivery.
"""

import os
import logging
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import asyncio
import json

import yfinance as yf
import pandas as pd
import pytz
import requests
# Removed Anthropic import - using direct HTTP requests instead
from telegram import Bot, Update
from telegram.ext import Application, CommandHandler
from telegram.error import TelegramError
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv
import pandas_market_calendars as mcal

# Load environment variables (only for local development)
# In production (Railway), environment variables are set directly
if os.path.exists('.env'):
    load_dotenv(override=False)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('market_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MarketAgent:
    """Main agent class for market data collection and Telegram delivery."""
    
    def __init__(self):
        """Initialize the market agent with configuration."""
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.anthropic_api_key = os.getenv('ANTHROPIC_API_KEY')
        self.timezone = pytz.timezone(os.getenv('TIMEZONE', 'US/Eastern'))
        
        # Validate required environment variables
        if not all([self.telegram_token, self.telegram_chat_id, self.anthropic_api_key]):
            raise ValueError("Missing required environment variables. Check TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, and ANTHROPIC_API_KEY")
        
        # Initialize clients
        self.telegram_bot = Bot(token=self.telegram_token)
        self.application = Application.builder().token(self.telegram_token).build()
        # Store API key for direct HTTP requests (avoiding proxies issue)
        self.anthropic_api_key = self.anthropic_api_key
        self.scheduler = AsyncIOScheduler(timezone=self.timezone)
        
        # Core tickers for major indexes (removed invalid bond symbols)
        self.core_tickers = ['SPY', 'QQQ', 'VXX', 'SVXY', 'ARKG', 'IWM']
        
        # Additional tickers from environment
        extra_tickers = os.getenv('EXTRA_TICKERS', '')
        self.additional_tickers = [ticker.strip() for ticker in extra_tickers.split(',') if ticker.strip()]
        
        # All tickers to track
        self.all_tickers = self.core_tickers + self.additional_tickers
        
        # Market calendar
        self.market_calendar = mcal.get_calendar('XNYS')
        
        logger.info(f"Market Agent initialized with {len(self.all_tickers)} tickers")
        logger.info(f"Core tickers: {self.core_tickers}")
        if self.additional_tickers:
            logger.info(f"Additional tickers: {self.additional_tickers}")

    async def fetch_ticker_data_direct_api(self, ticker: str) -> Dict:
        """Fetch data using direct Yahoo Finance API as fallback."""
        try:
            
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if 'chart' in data and 'result' in data['chart'] and data['chart']['result']:
                    result = data['chart']['result'][0]
                    if 'meta' in result:
                        meta = result['meta']
                        
                        current_price = meta.get('regularMarketPrice')
                        open_price = meta.get('regularMarketOpen')
                        high_price = meta.get('regularMarketDayHigh')
                        low_price = meta.get('regularMarketDayLow')
                        prev_close = meta.get('previousClose')
                        
                        # Calculate percentage change
                        if current_price and prev_close:
                            pct_change = ((current_price - prev_close) / prev_close) * 100
                        else:
                            pct_change = None
                        
                        logger.info(f"Direct API success for {ticker}: ${current_price:.2f} ({pct_change:+.2f}%)")
                        return {
                            'current': current_price,
                            'open': open_price,
                            'high': high_price,
                            'low': low_price,
                            'prev_close': prev_close,
                            'pct_change': pct_change,
                            'name': ticker
                        }
                else:
                    logger.warning(f"Direct API: No chart data for {ticker}")
            elif response.status_code == 429:
                logger.warning(f"Direct API rate limited for {ticker}, will retry")
                raise Exception("Rate limited")
            else:
                logger.error(f"Direct API failed for {ticker}: HTTP {response.status_code}")
            
            return {
                'current': None,
                'open': None,
                'high': None,
                'low': None,
                'prev_close': None,
                'pct_change': None,
                'name': ticker,
                'error': f'Direct API failed: HTTP {response.status_code}'
            }
            
        except Exception as e:
            logger.error(f"Direct API error for {ticker}: {e}")
            return {
                'current': None,
                'open': None,
                'high': None,
                'low': None,
                'prev_close': None,
                'pct_change': None,
                'name': ticker,
                'error': str(e)
            }

    def is_trading_day(self, date: datetime) -> bool:
        """Check if the given date is a U.S. trading day."""
        try:
            schedule = self.market_calendar.schedule(start_date=date.date(), end_date=date.date())
            return not schedule.empty
        except Exception as e:
            logger.error(f"Error checking trading day: {e}")
            return False

    def get_previous_trading_day(self, date: datetime) -> datetime:
        """Get the most recent trading day before the given date."""
        try:
            # Look back up to 10 days to find the previous trading day
            for days_back in range(1, 11):
                check_date = date - timedelta(days=days_back)
                if self.is_trading_day(check_date):
                    return check_date
            
            # If no trading day found in the last 10 days, return 5 days ago as fallback
            logger.warning(f"No trading day found in last 10 days, using {date - timedelta(days=5)}")
            return date - timedelta(days=5)
        except Exception as e:
            logger.error(f"Error getting previous trading day: {e}")
            return date - timedelta(days=1)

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

    async def fetch_ticker_data_with_retry(self, ticker: str, max_retries: int = 3) -> Dict:
        """Fetch data for a single ticker with retry logic."""
        for attempt in range(max_retries):
            try:
                # Add initial delay to avoid rate limiting
                if attempt > 0:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                
                # Try direct API first since it's more reliable and not rate-limited
                logger.info(f"Trying direct API for {ticker}...")
                direct_result = await self.fetch_ticker_data_direct_api(ticker)
                if direct_result.get('current') is not None:
                    logger.info(f"Direct API success for {ticker}: ${direct_result['current']:.2f}")
                    return direct_result
                
                # Fallback to yfinance if direct API fails
                logger.info(f"Direct API failed for {ticker}, trying yfinance...")
                stock = yf.Ticker(ticker)
                
                # Try fast_info first (more reliable and faster)
                try:
                    fast_info = stock.fast_info
                    current_price = fast_info.get('lastPrice')
                    open_price = fast_info.get('open')
                    high_price = fast_info.get('dayHigh')
                    low_price = fast_info.get('dayLow')
                    prev_close = fast_info.get('previousClose')
                    name = ticker  # fast_info doesn't have company name
                    
                    # Validate we got the essential data
                    if current_price is None:
                        raise Exception("No current price in fast_info")
                except Exception as fast_error:
                    logger.warning(f"Fast info failed for {ticker}, trying detailed info: {fast_error}")
                    # Fallback to detailed info
                    try:
                        info = stock.info
                        current_price = info.get('currentPrice', info.get('regularMarketPrice'))
                        open_price = info.get('open', info.get('regularMarketOpen'))
                        high_price = info.get('dayHigh', info.get('regularMarketDayHigh'))
                        low_price = info.get('dayLow', info.get('regularMarketDayLow'))
                        prev_close = info.get('previousClose', info.get('regularMarketPreviousClose'))
                        name = info.get('longName', ticker)
                    except Exception as info_error:
                        logger.warning(f"Detailed info also failed for {ticker}: {info_error}")
                        # Try historical data as last resort
                        try:
                            hist = stock.history(period="1d")
                            if not hist.empty:
                                latest = hist.iloc[-1]
                                current_price = latest['Close']
                                open_price = latest['Open']
                                high_price = latest['High']
                                low_price = latest['Low']
                                prev_close = latest['Close']  # Use close as prev_close for now
                                name = ticker
                            else:
                                raise Exception("No historical data available")
                        except Exception as hist_error:
                            logger.warning(f"Historical data also failed for {ticker}: {hist_error}")
                            # Final fallback: return error
                            raise Exception("All yfinance methods failed")
                
                # Calculate percentage change
                if current_price and prev_close:
                    pct_change = ((current_price - prev_close) / prev_close) * 100
                else:
                    pct_change = None
                
                result = {
                    'current': current_price,
                    'open': open_price,
                    'high': high_price,
                    'low': low_price,
                    'prev_close': prev_close,
                    'pct_change': pct_change,
                    'name': name
                }
                
                logger.info(f"Fetched data for {ticker}: ${current_price:.2f} ({pct_change:+.2f}%)")
                return result
                
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1} failed for {ticker}: {e}")
                if attempt < max_retries - 1:
                    # Exponential backoff: wait 2^attempt seconds
                    wait_time = 2 ** attempt
                    logger.info(f"Retrying {ticker} in {wait_time} seconds...")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"All {max_retries} attempts failed for {ticker}: {e}")
                    return {
                        'current': None,
                        'open': None,
                        'high': None,
                        'low': None,
                        'prev_close': None,
                        'pct_change': None,
                        'name': ticker,
                        'error': str(e)
                    }

    async def fetch_market_data(self) -> Dict:
        """Fetch current market data for all tickers."""
        market_data = {}
        
        for i, ticker in enumerate(self.all_tickers):
            market_data[ticker] = await self.fetch_ticker_data_with_retry(ticker)
            # Add longer delay between requests to avoid rate limiting
            if i < len(self.all_tickers) - 1:
                await asyncio.sleep(3)  # Increased from 1 to 3 seconds
        
        return market_data

    def format_market_table(self, market_data: Dict) -> str:
        """Format market data into a readable table."""
        table_lines = ["| Ticker | Current | Change | Open | High | Low |"]
        table_lines.append("|--------|---------|--------|------|------|-----|")
        
        for ticker, data in market_data.items():
            if data.get('error'):
                table_lines.append(f"| {ticker} | ERROR | - | - | - | - |")
                continue
                
            current = f"${data['current']:.2f}" if data['current'] else "N/A"
            change = f"{data['pct_change']:+.2f}%" if data['pct_change'] is not None else "N/A"
            open_price = f"${data['open']:.2f}" if data['open'] else "N/A"
            high = f"${data['high']:.2f}" if data['high'] else "N/A"
            low = f"${data['low']:.2f}" if data['low'] else "N/A"
            
            table_lines.append(f"| {ticker} | {current} | {change} | {open_price} | {high} | {low} |")
        
        return "\n".join(table_lines)

    async def generate_summary(self, market_data: Dict, session: str, timestamp: datetime) -> str:
        """Generate AI summary using Claude."""
        market_table = self.format_market_table(market_data)
        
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
        
        # Add data source information
        data_source = "real-time data" if self.is_trading_day(timestamp) else "most recent trading day data"
        
        prompt = f"""You are a financial analyst providing a concise market summary. 

Current market data:
{market_table}

Context: {context} at {timestamp.strftime('%Y-%m-%d %H:%M ET')}
Data Source: {data_source}

Please provide a factual, professional summary (≤7 lines) focusing on:
1. Key index movements (SPY=S&P 500, QQQ=NASDAQ, VXX=VIX, SVXY=Short VIX)
2. Notable patterns or significant changes
3. One clear "Takeaway" line at the end

Tone: {tone}. Be factual, avoid speculation, focus on data-driven insights."""

        try:
            # Use direct HTTP request to avoid proxies issue
            import requests
            
            headers = {
                "x-api-key": self.anthropic_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }
            
            data = {
                "model": "claude-3-5-sonnet-20241022",
                "max_tokens": 500,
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
                    return f"Market data retrieved but AI summary unavailable. No content in response."
            else:
                logger.error(f"Anthropic API error: HTTP {response.status_code}")
                return f"Market data retrieved but AI summary unavailable. API error: {response.status_code}"
            
        except Exception as e:
            logger.error(f"Error generating AI summary: {e}")
            return f"Market data retrieved but AI summary unavailable. Error: {str(e)}"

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

    async def create_market_summary(self, session: str) -> None:
        """Create and send a complete market summary."""
        try:
            now = datetime.now(self.timezone)
            timestamp = now.strftime('%Y-%m-%d %H:%M ET')
            
            # Check if it's a trading day
            if not self.is_trading_day(now):
                logger.info(f"Skipping summary - not a trading day: {now.date()}")
                return
            
            logger.info(f"Creating {session} market summary at {timestamp}")
            
            # Fetch market data
            market_data = await self.fetch_market_data()
            
            # Generate AI summary
            ai_summary = await self.generate_summary(market_data, session, now)
            
            # Format final message
            header = f"📊 **Market {session.title()} Summary** - {timestamp}"
            message = f"{header}\n\n{ai_summary}"
            
            # Send to Telegram
            success = await self.send_telegram_message(message)
            
            if success:
                logger.info(f"Successfully sent {session} market summary")
            else:
                logger.error(f"Failed to send {session} market summary")
                
        except Exception as e:
            logger.error(f"Error creating market summary: {e}")

    async def create_market_summary_forced(self, session: str) -> None:
        """Create and send a complete market summary (forced, bypasses trading day check)."""
        try:
            now = datetime.now(self.timezone)
            
            # Check if it's a trading day
            if not self.is_trading_day(now):
                logger.info(f"Not a trading day: {now.date()}. Using most recent trading day data.")
                # Get the previous trading day for the timestamp
                previous_trading_day = self.get_previous_trading_day(now)
                timestamp = previous_trading_day.strftime('%Y-%m-%d %H:%M ET')
                logger.info(f"Using previous trading day timestamp: {timestamp}")
                # Use the most recent trading day data
                market_data = await self.fetch_market_data_recent()
                session = "post"  # Use post-market session for weekend data
            else:
                # It's a trading day, use current time
                timestamp = now.strftime('%Y-%m-%d %H:%M ET')
                logger.info(f"Creating forced {session} market summary at {timestamp}")
                # Fetch current market data
                market_data = await self.fetch_market_data()
            
            # Debug: Log the market data to see what we're getting
            logger.info(f"Market data fetched: {len(market_data)} tickers")
            for ticker, data in market_data.items():
                if data.get('error'):
                    logger.error(f"Error in {ticker}: {data['error']}")
                else:
                    logger.info(f"{ticker}: ${data.get('current', 'N/A')} ({data.get('pct_change', 'N/A')}%)")
            
            # Generate AI summary with corrected timestamp
            if not self.is_trading_day(now):
                # Use the previous trading day datetime for AI context
                ai_timestamp = previous_trading_day
            else:
                # Use current datetime for trading days
                ai_timestamp = now
            
            ai_summary = await self.generate_summary(market_data, session, ai_timestamp)
            
            # Format final message
            header = f"📊 **Market {session.title()} Summary** - {timestamp} (Manual)"
            message = f"{header}\n\n{ai_summary}"
            
            # Send to Telegram
            success = await self.send_telegram_message(message)
            
            if success:
                logger.info(f"Successfully sent forced {session} market summary")
            else:
                logger.error(f"Failed to send forced {session} market summary")
                
        except Exception as e:
            logger.error(f"Error creating forced market summary: {e}")

    async def fetch_market_data_recent(self) -> Dict:
        """Fetch market data from the most recent trading day using direct API."""
        market_data = {}
        
        for ticker in self.all_tickers:
            try:
                # Use direct API for recent data (more reliable)
                logger.info(f"Fetching recent data for {ticker} via direct API...")
                result = await self.fetch_ticker_data_direct_api(ticker)
                
                if result.get('current') is not None:
                    logger.info(f"Recent data success for {ticker}: ${result['current']:.2f} ({result.get('pct_change', 0):+.2f}%)")
                    market_data[ticker] = result
                else:
                    # Fallback to yfinance if direct API fails
                    logger.warning(f"Direct API failed for {ticker}, trying yfinance...")
                    stock = yf.Ticker(ticker)
                    
                    # Get historical data for the last 5 days to find most recent trading day
                    hist = stock.history(period="5d")
                    
                    if hist.empty:
                        logger.warning(f"No historical data for {ticker}")
                        market_data[ticker] = {
                            'current': None,
                            'open': None,
                            'high': None,
                            'low': None,
                            'prev_close': None,
                            'pct_change': None,
                            'name': ticker,
                            'error': 'No historical data'
                        }
                        continue
                    
                    # Get the most recent trading day data
                    latest_data = hist.iloc[-1]
                    prev_data = hist.iloc[-2] if len(hist) > 1 else latest_data
                    
                    current_price = latest_data['Close']
                    open_price = latest_data['Open']
                    high_price = latest_data['High']
                    low_price = latest_data['Low']
                    prev_close = prev_data['Close']
                    
                    # Calculate percentage change
                    if current_price and prev_close:
                        pct_change = ((current_price - prev_close) / prev_close) * 100
                    else:
                        pct_change = None
                    
                    market_data[ticker] = {
                        'current': current_price,
                        'open': open_price,
                        'high': high_price,
                        'low': low_price,
                        'prev_close': prev_close,
                        'pct_change': pct_change,
                        'name': ticker
                    }
                    
                    logger.info(f"Fetched recent data for {ticker}: ${current_price:.2f} ({pct_change:+.2f}%)")
                
            except Exception as e:
                logger.error(f"Error fetching recent data for {ticker}: {e}")
                market_data[ticker] = {
                    'current': None,
                    'open': None,
                    'high': None,
                    'low': None,
                    'prev_close': None,
                    'pct_change': None,
                    'name': ticker,
                    'error': str(e)
                }
        
        return market_data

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

    async def now_command(self, update: Update, context) -> None:
        """Handle /now command to trigger immediate market summary."""
        try:
            # Check if message is from authorized chat
            if str(update.effective_chat.id) != self.telegram_chat_id:
                await update.message.reply_text("Unauthorized access.")
                return
            
            # Send acknowledgment
            await update.message.reply_text("📊 Generating market summary...")
            
            # Determine session based on current time
            now = datetime.now(self.timezone)
            session = self.get_market_session(now)
            
            # Create and send summary (bypass trading day check for /now command)
            await self.create_market_summary_forced(session)
            
        except Exception as e:
            logger.error(f"Error handling /now command: {e}")
            try:
                await update.message.reply_text(f"Error generating summary: {str(e)}")
            except:
                pass

    async def intraday_snapshot(self) -> None:
        """Create intraday snapshot if launched during market hours."""
        session = self.get_market_session(datetime.now(self.timezone))
        if session == "regular":
            await self.create_market_summary("regular")

    def setup_scheduler(self) -> None:
        """Set up the scheduling system."""
        # Market open at 9:31 ET
        self.scheduler.add_job(
            self.market_open_summary,
            trigger=CronTrigger(hour=9, minute=31, timezone=self.timezone),
            id='market_open',
            name='Market Open Summary',
            replace_existing=True
        )

        # Intraday updates at 10:00 ET and 10:30 ET (regular session)
        self.scheduler.add_job(
            self.mid_morning_summary,
            trigger=CronTrigger(hour=10, minute=0, timezone=self.timezone),
            id='update_1000',
            name='10:00 Update',
            replace_existing=True
        )
        self.scheduler.add_job(
            self.mid_morning_summary,
            trigger=CronTrigger(hour=10, minute=30, timezone=self.timezone),
            id='update_1030',
            name='10:30 Update',
            replace_existing=True
        )

        # Midday update at 12:00 ET (regular session)
        self.scheduler.add_job(
            self.midday_summary,
            trigger=CronTrigger(hour=12, minute=0, timezone=self.timezone),
            id='update_1200',
            name='12:00 Update',
            replace_existing=True
        )

        # Afternoon updates at 13:30 ET and 14:50 ET (regular session)
        self.scheduler.add_job(
            self.midday_summary,
            trigger=CronTrigger(hour=13, minute=30, timezone=self.timezone),
            id='update_1330',
            name='13:30 Update',
            replace_existing=True
        )
        self.scheduler.add_job(
            self.midday_summary,
            trigger=CronTrigger(hour=14, minute=50, timezone=self.timezone),
            id='update_1450',
            name='14:50 Update',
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

        logger.info("Scheduler configured for 09:31, 10:00, 10:30, 12:00, 13:30, 14:50, and 15:59 ET")
        
        # Add command handlers
        self.application.add_handler(CommandHandler("now", self.now_command))

    async def start(self) -> None:
        """Start the market agent."""
        try:
            logger.info("Starting Market Agent...")
            
            # Setup scheduler
            self.setup_scheduler()
            
            # Start scheduler
            self.scheduler.start()
            logger.info("Scheduler started")
            
            # Start Telegram bot with webhook cleanup
            try:
                # Delete any existing webhook to avoid conflicts
                await self.telegram_bot.delete_webhook(drop_pending_updates=True)
                logger.info("Deleted existing webhook")
            except Exception as e:
                logger.warning(f"Could not delete webhook: {e}")
            
            await self.application.initialize()
            await self.application.start()
            
            # Start polling with retry logic for conflict errors
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    await self.application.updater.start_polling()
                    logger.info("Telegram bot started with /now command")
                    break
                except Exception as e:
                    if "Conflict" in str(e) and "getUpdates" in str(e):
                        logger.warning(f"Telegram conflict error (attempt {attempt + 1}/{max_retries}): {e}")
                        if attempt < max_retries - 1:
                            await asyncio.sleep(5 * (attempt + 1))  # Exponential backoff
                            # Try to delete webhook again
                            try:
                                await self.telegram_bot.delete_webhook(drop_pending_updates=True)
                                logger.info("Deleted webhook on retry")
                            except:
                                pass
                        else:
                            logger.error("Failed to start Telegram bot after all retries")
                            raise
                    else:
                        raise
            
            # Check if we should send an intraday snapshot
            await self.intraday_snapshot()
            
            # Keep running
            logger.info("Market Agent is running. Press Ctrl+C to stop.")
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
            logger.info("Market Agent stopped")

async def main():
    """Main entry point."""
    try:
        logger.info("Starting Market Agent initialization...")
        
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
        
        agent = MarketAgent()
        logger.info("Market Agent created successfully")
        
        await agent.start()
    except Exception as e:
        logger.error(f"Failed to start Market Agent: {e}")
        logger.error(f"Exception type: {type(e).__name__}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
