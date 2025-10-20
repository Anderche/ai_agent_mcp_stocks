#!/usr/bin/env python3
"""
Enhanced Market Agent with MCP Integration (v2.0)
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

# Import our MCP components with fallback
try:
    from mcp_client import FinancialMCPClient
    from agentive_engine import SimpleAgentiveEngine
    MCP_AVAILABLE = True
except ImportError as e:
    logger.warning(f"MCP components not available: {e}")
    FinancialMCPClient = None
    SimpleAgentiveEngine = None
    MCP_AVAILABLE = False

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
        
        # Initialize MCP components with fallback
        if MCP_AVAILABLE:
            try:
                self.mcp_client = FinancialMCPClient()
                self.agentive_engine = SimpleAgentiveEngine()
                self.mcp_available = True
                logger.info("MCP components initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize MCP components: {e}")
                self.mcp_client = None
                self.agentive_engine = None
                self.mcp_available = False
        else:
            self.mcp_client = None
            self.agentive_engine = None
            self.mcp_available = False
            logger.warning("MCP components not available, running in fallback mode")
        
        # Core tickers (removed invalid bond symbols - will use FRED API instead)
        self.core_tickers = ['SPY', 'QQQ', 'VXX', 'SVXY', 'ARKG', 'IWM']
        extra_tickers = os.getenv('EXTRA_TICKERS', '')
        self.additional_tickers = [ticker.strip() for ticker in extra_tickers.split(',') if ticker.strip()]
        self.all_tickers = self.core_tickers + self.additional_tickers
        
        # Market calendar
        self.market_calendar = mcal.get_calendar('XNYS')
        
        # Session management
        self.user_sessions = {}
        
        logger.info(f"Enhanced Market Agent initialized with {len(self.all_tickers)} tickers")
        if self.mcp_available and self.mcp_client:
            logger.info("MCP Server and Agentive Engine ready")
        else:
            logger.info("Running in fallback mode without MCP components")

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
            
            # Check if MCP components are available
            if not self.agentive_engine:
                await update.message.reply_text(
                    "❌ Enhanced features temporarily unavailable. "
                    "Please use /now for market summaries or try again later."
                )
                return
            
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
            
            # Determine if we should use current day or last trading day data
            if self.is_trading_day(now):
                data_date = now
                date_label = "Today"
                logger.info(f"Creating {session} market summary for {date_label} at {timestamp}")
            else:
                # Use last trading day data
                data_date = self.get_previous_trading_day(now)
                date_label = f"Last Trading Day ({data_date.strftime('%Y-%m-%d')})"
                logger.info(f"Creating {session} market summary for {date_label} at {timestamp}")
            
            # Use MCP client to get market data (with fallback)
            if self.mcp_client:
                try:
                    market_data = await self.mcp_client.get_market_data(self.all_tickers, "1d")
                    # Check if MCP returned an error response
                    if isinstance(market_data, dict) and "error" in market_data:
                        logger.warning(f"MCP client returned error: {market_data['error']}, using fallback")
                        market_data = await self.get_market_data_fallback(data_date)
                except Exception as e:
                    logger.warning(f"MCP client failed, using fallback: {e}")
                    market_data = await self.get_market_data_fallback(data_date)
            else:
                logger.info("Using fallback market data method")
                market_data = await self.get_market_data_fallback(data_date)
            
            # Generate AI summary using Claude
            ai_summary = await self.generate_enhanced_summary(market_data, session, now)
            
            # Format final message
            header = f"📊 **Enhanced Market {session.title()} Summary** - {date_label} - {timestamp}"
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
            
            # Get FRED bond yield data
            bond_yields = await self.get_fred_bond_yields()
            
            # Format bond yields for prompt with enhanced analysis context
            bond_yields_text = "No bond yield data available"
            if bond_yields:
                bond_lines = []
                # Group by maturity
                bills = {k: v for k, v in bond_yields.items() if 'Month' in k}
                notes = {k: v for k, v in bond_yields.items() if 'Year' in k and int(k.split('-')[0]) <= 10}
                bonds = {k: v for k, v in bond_yields.items() if 'Year' in k and int(k.split('-')[0]) > 10}
                
                # Add yield curve analysis
                if bills and notes and bonds:
                    short_yield = bills.get('3-Month', 0)
                    long_yield = bonds.get('30-Year', 0)
                    curve_spread = long_yield - short_yield
                    
                    if curve_spread > 0:
                        curve_shape = "Normal Curve (Bull Steepening)" if curve_spread > 1.0 else "Normal Curve"
                    elif curve_spread < -0.5:
                        curve_shape = "Inverted Curve (Recession Signal)"
                    else:
                        curve_shape = "Flat Curve (Uncertainty)"
                    
                    bond_lines.append(f"**Yield Curve:** {curve_shape} (30Y-3M spread: {curve_spread:+.2f}%)")
                    bond_lines.append("")
                
                if bills:
                    bond_lines.append("**Bills:** " + ", ".join([f"{k}: {v:.2f}%" for k, v in bills.items()]))
                if notes:
                    bond_lines.append("**Notes:** " + ", ".join([f"{k}: {v:.2f}%" for k, v in notes.items()]))
                if bonds:
                    bond_lines.append("**Bonds:** " + ", ".join([f"{k}: {v:.2f}%" for k, v in bonds.items()]))
                
                # Add key yield relationships
                if '2-Year' in bond_yields and '10-Year' in bond_yields:
                    spread_2_10 = bond_yields['10-Year'] - bond_yields['2-Year']
                    bond_lines.append(f"**2Y-10Y Spread:** {spread_2_10:+.2f}% ({'Normal' if spread_2_10 > 0 else 'Inverted'})")
                
                if '3-Month' in bond_yields and '10-Year' in bond_yields:
                    spread_3m_10y = bond_yields['10-Year'] - bond_yields['3-Month']
                    bond_lines.append(f"**3M-10Y Spread:** {spread_3m_10y:+.2f}% ({'Normal' if spread_3m_10y > 0 else 'Inverted'})")
                
                bond_yields_text = "\n".join(bond_lines) if bond_lines else "No bond yield data available"
            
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
            
            prompt = f"""You are an elite financial analyst with comprehensive market expertise and autonomous research capabilities. Provide an extensive, professional market analysis.

**Current Market Data:**
{market_table}

**Additional Context:**
{additional_context}

**Treasury Yield Data (FRED):**
{bond_yields_text}

**Analysis Request:** {context} at {timestamp.strftime('%Y-%m-%d %H:%M ET')}

**COMPREHENSIVE ANALYSIS FRAMEWORK:**

**1. MARKET OVERVIEW & INDEX PERFORMANCE**
- Analyze SPY (S&P 500), QQQ (NASDAQ), IWM (Russell 2000), ARKG (Genomics)
- Compare performance relative to recent sessions and key support/resistance levels
- Identify sector rotation patterns and market breadth indicators

**2. VOLATILITY & RISK ASSESSMENT**
- Deep dive into VXX (VIX) and SVXY (Short VIX) dynamics
- Assess fear/greed indicators and market stress levels
- Evaluate correlation breakdowns and volatility regime shifts

**3. INTEREST RATE & TREASURY ANALYSIS**
- Analyze Treasury yield movements across all maturities (1M-30Y)
- Assess yield curve shape: normal, inverted, or flat curve implications
- Identify yield curve steepening/flattening trends and market implications
- Evaluate short-term vs. long-term yield relationships and Fed policy signals
- Analyze impact on growth vs. value stocks, financials, and REITs
- Assess real yield implications for risk assets and inflation expectations

**4. TECHNICAL & MOMENTUM INDICATORS**
- Identify key technical levels, breakouts, and breakdowns
- Assess momentum divergence and trend strength
- Evaluate volume patterns and institutional flow indicators

**5. MARKET SENTIMENT & POSITIONING**
- Analyze overall market psychology and positioning extremes
- Assess contrarian signals and sentiment indicators
- Evaluate institutional vs. retail behavior patterns

**6. SECTOR & THEMATIC ANALYSIS**
- Identify leading/lagging sectors and thematic trends
- Assess growth vs. value, large vs. small cap dynamics
- Evaluate emerging themes and rotation opportunities

**7. RISK FACTORS & CATALYSTS**
- Identify immediate risk factors and potential catalysts
- Assess geopolitical and macroeconomic headwinds/tailwinds
- Evaluate earnings, economic data, and Fed policy implications

**8. TRADING IMPLICATIONS & OPPORTUNITIES**
- Provide specific trading/investment implications
- Identify potential opportunities and risk management levels
- Suggest portfolio positioning adjustments

**OUTPUT FORMAT:**
Provide a comprehensive analysis (≤15 lines) with clear sections and actionable insights. Be factual, data-driven, and leverage your autonomous research capabilities for deeper analysis.

**CRITICAL BOND YIELD ANALYSIS REQUIREMENTS:**
- Always analyze the yield curve shape and its implications for market direction
- Comment on yield curve inversions, steepening, or flattening trends
- Assess Fed policy implications based on short-term vs. long-term yield relationships
- Evaluate impact on sector rotation (financials, REITs, utilities, growth vs. value)
- Include specific yield spread analysis (2Y-10Y, 3M-10Y) in your assessment

**Tone**: {tone}. Maintain professional expertise while being accessible and actionable."""

            # Use Claude API
            headers = {
                "x-api-key": self.anthropic_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }
            
            data = {
                "model": "claude-3-5-sonnet-20241022",
                "max_tokens": 1200,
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
        """Format comprehensive market data for Claude analysis."""
        lines = []
        lines.append("| Symbol | Price | Change% | Volume | High | Low | 52W High | 52W Low |")
        lines.append("|--------|-------|---------|--------|------|-----|----------|---------|")
        
        for symbol, data in market_data.items():
            if "error" in data:
                lines.append(f"| {symbol} | ERROR | - | - | - | - | - | - |")
                continue
            
            price = data.get("current_price", 0)
            change = data.get("change_percent", 0)
            volume = data.get("volume", 0)
            high = data.get("high", 0)
            low = data.get("low", 0)
            year_high = data.get("fifty_two_week_high", 0)
            year_low = data.get("fifty_two_week_low", 0)
            
            change_str = f"+{change:.2f}%" if change >= 0 else f"{change:.2f}%"
            
            lines.append(f"| {symbol} | ${price:.2f} | {change_str} | {volume:,} | ${high:.2f} | ${low:.2f} | ${year_high:.2f} | ${year_low:.2f} |")
        
        # Add market summary statistics
        lines.append("")
        lines.append("**MARKET STATISTICS:**")
        
        # Calculate market breadth
        total_symbols = len([d for d in market_data.values() if "error" not in d])
        positive_symbols = len([d for d in market_data.values() if "error" not in d and d.get("change_percent", 0) > 0])
        negative_symbols = total_symbols - positive_symbols
        
        lines.append(f"• Market Breadth: {positive_symbols}/{total_symbols} symbols positive")
        lines.append(f"• Average Change: {sum(d.get('change_percent', 0) for d in market_data.values() if 'error' not in d) / max(total_symbols, 1):.2f}%")
        
        # Identify strongest/weakest performers
        valid_data = {k: v for k, v in market_data.items() if "error" not in v}
        if valid_data:
            strongest = max(valid_data.items(), key=lambda x: x[1].get("change_percent", 0))
            weakest = min(valid_data.items(), key=lambda x: x[1].get("change_percent", 0))
            lines.append(f"• Strongest: {strongest[0]} ({strongest[1].get('change_percent', 0):+.2f}%)")
            lines.append(f"• Weakest: {weakest[0]} ({weakest[1].get('change_percent', 0):+.2f}%)")
        
        # Add sector analysis
        lines.append("")
        lines.append("**SECTOR ANALYSIS:**")
        sector_mapping = {
            "SPY": "Large Cap (S&P 500)",
            "QQQ": "Technology (NASDAQ)",
            "IWM": "Small Cap (Russell 2000)",
            "ARKG": "Genomics/Biotech",
            "VXX": "Volatility (VIX)",
            "SVXY": "Short Volatility"
        }
        
        for symbol, sector in sector_mapping.items():
            if symbol in valid_data:
                change = valid_data[symbol].get("change_percent", 0)
                lines.append(f"• {sector}: {change:+.2f}%")
        
        return "\n".join(lines)

    async def get_additional_context(self) -> str:
        """Get comprehensive additional context using MCP tools."""
        try:
            context_parts = []
            
            # Check if MCP client is available
            if not self.mcp_client:
                return "Enhanced context unavailable (MCP components not available)"
            
            # Get VIX volatility metrics
            vix_data = await self.mcp_client.get_volatility_metrics("^VIX")
            if "error" not in vix_data:
                vix_level = vix_data.get("volatility_percent", 0)
                vix_change = vix_data.get("change_percent", 0)
                context_parts.append(f"VIX: {vix_level:.1f}% ({vix_change:+.1f}%)")
            
            # Get comprehensive market sentiment
            sentiment_data = await self.mcp_client.get_social_sentiment("SPY")
            if "error" not in sentiment_data:
                sentiment = sentiment_data.get("sentiment", "neutral")
                confidence = sentiment_data.get("confidence", 0.5)
                context_parts.append(f"Market Sentiment: {sentiment} ({confidence:.1%} confidence)")
            
            # Get recent market news with categorization
            news_data = await self.mcp_client.search_financial_news("market", "24h")
            if news_data and "error" not in news_data[0]:
                context_parts.append(f"Recent Market News: {len(news_data)} articles")
                
                # Categorize news sentiment
                positive_news = sum(1 for article in news_data if article.get("sentiment", "").lower() in ["positive", "bullish"])
                negative_news = sum(1 for article in news_data if article.get("sentiment", "").lower() in ["negative", "bearish"])
                if positive_news > negative_news:
                    news_sentiment = "Positive bias"
                elif negative_news > positive_news:
                    news_sentiment = "Negative bias"
                else:
                    news_sentiment = "Neutral"
                context_parts.append(f"News Sentiment: {news_sentiment}")
            
            # Get correlation analysis (using available method)
            correlation_data = await self.mcp_client.analyze_correlation(["SPY", "QQQ", "IWM", "VXX"])
            if "error" not in correlation_data:
                correlations = correlation_data.get("correlations", {})
                if correlations:
                    # Calculate average correlation
                    corr_values = [v for v in correlations.values() if isinstance(v, (int, float))]
                    if corr_values:
                        avg_correlation = sum(corr_values) / len(corr_values)
                        if avg_correlation > 0.8:
                            correlation_regime = "High Correlation (Risk-On)"
                        elif avg_correlation < 0.3:
                            correlation_regime = "Low Correlation (Risk-Off)"
                        else:
                            correlation_regime = "Normal Correlation"
                        context_parts.append(f"Correlation Regime: {correlation_regime}")
            
            # Get sector performance data
            sector_data = await self.mcp_client.get_sector_performance()
            if "error" not in sector_data:
                top_sector = sector_data.get("top_performer", "N/A")
                bottom_sector = sector_data.get("bottom_performer", "N/A")
                context_parts.append(f"Leading Sector: {top_sector}")
                context_parts.append(f"Lagging Sector: {bottom_sector}")
            
            # Get economic calendar highlights
            econ_data = await self.mcp_client.get_economic_calendar("today")
            if "error" not in econ_data[0]:
                important_events = [event for event in econ_data if event.get("importance", "").lower() == "high"]
                if important_events:
                    context_parts.append(f"High Impact Events Today: {len(important_events)}")
            
            # Get market breadth indicators
            breadth_data = await self.mcp_client.get_market_breadth()
            if "error" not in breadth_data:
                advancing = breadth_data.get("advancing_stocks", 0)
                declining = breadth_data.get("declining_stocks", 0)
                if advancing > declining:
                    breadth_sentiment = f"Breadth Positive ({advancing}/{declining})"
                else:
                    breadth_sentiment = f"Breadth Negative ({advancing}/{declining})"
                context_parts.append(f"Market Breadth: {breadth_sentiment}")
            
            # Get options flow data (use SPY as default symbol)
            options_data = await self.mcp_client.get_options_flow("SPY")
            if "error" not in options_data:
                put_call_ratio = options_data.get("put_call_ratio", 0)
                if put_call_ratio > 1.0:
                    options_sentiment = f"Bearish (PCR: {put_call_ratio:.2f})"
                else:
                    options_sentiment = f"Bullish (PCR: {put_call_ratio:.2f})"
                context_parts.append(f"Options Sentiment: {options_sentiment}")
            
            # Get institutional flow data
            flow_data = await self.mcp_client.get_institutional_flows()
            if "error" not in flow_data:
                net_flow = flow_data.get("net_institutional_flow", 0)
                if net_flow > 0:
                    flow_direction = f"Institutional Buying (+${abs(net_flow):,.0f}M)"
                else:
                    flow_direction = f"Institutional Selling (-${abs(net_flow):,.0f}M)"
                context_parts.append(f"Institutional Flow: {flow_direction}")
            
            # Get correlation analysis (using the dedicated method)
            correlation_data = await self.mcp_client.get_correlation_analysis(["SPY", "QQQ", "IWM", "VXX"])
            if "error" not in correlation_data:
                avg_correlation = correlation_data.get("average_correlation", 0)
                if avg_correlation > 0.8:
                    correlation_regime = "High Correlation (Risk-On)"
                elif avg_correlation < 0.3:
                    correlation_regime = "Low Correlation (Risk-Off)"
                else:
                    correlation_regime = "Normal Correlation"
                context_parts.append(f"Correlation Regime: {correlation_regime}")
            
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

    async def get_market_data_fallback(self, data_date: datetime = None) -> Dict:
        """Fallback method to get market data without MCP client."""
        try:
            import yfinance as yf
            market_data = {}
            
            # Use provided date or current date
            if data_date is None:
                data_date = datetime.now(self.timezone)
            
            for ticker in self.all_tickers:
                try:
                    stock = yf.Ticker(ticker)
                    info = stock.info
                    
                    current_price = info.get('currentPrice', info.get('regularMarketPrice'))
                    open_price = info.get('open', info.get('regularMarketOpen'))
                    high_price = info.get('dayHigh', info.get('regularMarketDayHigh'))
                    low_price = info.get('dayLow', info.get('regularMarketDayLow'))
                    prev_close = info.get('previousClose', info.get('regularMarketPreviousClose'))
                    
                    # Calculate percentage change
                    if current_price and prev_close:
                        pct_change = ((current_price - prev_close) / prev_close) * 100
                    else:
                        pct_change = 0
                    
                    market_data[ticker] = {
                        'current_price': current_price or 0,
                        'change_percent': pct_change,
                        'volume': info.get('volume', 0),
                        'high': high_price or current_price or 0,
                        'low': low_price or current_price or 0,
                        'fifty_two_week_high': info.get('fiftyTwoWeekHigh', 0),
                        'fifty_two_week_low': info.get('fiftyTwoWeekLow', 0)
                    }
                    
                    logger.info(f"Fallback data for {ticker}: ${current_price:.2f} ({pct_change:+.2f}%)")
                    
                except Exception as e:
                    logger.error(f"Error fetching fallback data for {ticker}: {e}")
                    market_data[ticker] = {
                        'current_price': 0,
                        'change_percent': 0,
                        'volume': 0,
                        'high': 0,
                        'low': 0,
                        'fifty_two_week_high': 0,
                        'fifty_two_week_low': 0,
                        'error': str(e)
                    }
            
            return market_data
            
        except Exception as e:
            logger.error(f"Error in fallback market data: {e}")
            return {}

    async def get_fred_bond_yields(self) -> Dict[str, float]:
        """Get bond yield data from FRED API using fredapi library."""
        try:
            # Try to import fredapi
            try:
                from fredapi import Fred
            except ImportError:
                logger.warning("fredapi library not available, skipping FRED data")
                return {}
            
            # FRED API key (get from environment - requires valid 32-character key)
            fred_api_key = os.getenv('FRED_API_KEY')
            
            if not fred_api_key:
                logger.warning("FRED_API_KEY not set - bond yield data unavailable. Get free API key at https://fred.stlouisfed.org/docs/api/api_key.html")
                return {}
            
            # FRED series IDs for Treasury yields
            bond_series = {
                'DGS1MO': '1-Month',
                'DGS3MO': '3-Month', 
                'DGS6MO': '6-Month',
                'DGS1': '1-Year',
                'DGS2': '2-Year',
                'DGS3': '3-Year',
                'DGS5': '5-Year',
                'DGS7': '7-Year',
                'DGS10': '10-Year',
                'DGS20': '20-Year',
                'DGS30': '30-Year'
            }
            
            bond_yields = {}
            
            # Initialize the Fred object with your API key
            fred = Fred(api_key=fred_api_key)
            
            for series_id, label in bond_series.items():
                try:
                    # Fetch the latest data point
                    data = fred.get_series(series_id, limit=1)
                    
                    if not data.empty and not pd.isna(data.iloc[-1]):
                        yield_value = float(data.iloc[-1])
                        bond_yields[label] = yield_value
                        logger.info(f"FRED {label}: {yield_value:.2f}%")
                    else:
                        logger.warning(f"No data available for {label} ({series_id})")
                        
                except Exception as e:
                    logger.warning(f"Error fetching {label} yield: {e}")
                    continue
            
            return bond_yields
            
        except Exception as e:
            logger.error(f"Error fetching FRED bond yields: {e}")
            return {}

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

        logger.info("Enhanced scheduler configured for 09:31, 10:00, 10:30, 12:00, 13:30, 14:50, and 15:59 ET")
        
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
            
            # Start MCP server if available
            if self.mcp_available and self.mcp_client:
                try:
                    await self.mcp_client.start_server()
                    logger.info("MCP server started successfully")
                except Exception as e:
                    logger.warning(f"Failed to start MCP server: {e}")
                    self.mcp_available = False
            
            # Setup scheduler
            self.setup_scheduler()
            
            # Start scheduler
            self.scheduler.start()
            logger.info("Enhanced scheduler started")
            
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
                    logger.info("Enhanced Telegram bot started with natural language processing")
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
                            logger.error("Failed to start Enhanced Telegram bot after all retries")
                            raise
                    else:
                        raise
            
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
            # Shutdown MCP server
            if self.mcp_available and self.mcp_client:
                try:
                    await self.mcp_client.stop_server()
                    logger.info("MCP server stopped")
                except Exception as e:
                    logger.warning(f"Error stopping MCP server: {e}")
            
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
