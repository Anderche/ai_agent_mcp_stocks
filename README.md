# Market Agent - Telegram + Yahoo Finance + Claude MCP

An MCP-style agent that automates twice-daily market summaries for major indexes (SPX, NDX, VIX, SVIX) and delivers concise alerts via Telegram. Combines Yahoo Finance data, Claude LLM summarization, and scheduled messaging for reliable, low-noise market insights.

## Features

- **Automated Scheduling**: Runs at market open (9:31 ET) and close (16:01 ET)
- **Core Index Tracking**: SPX, NDX, VIX, SVIX with optional additional tickers
- **AI Summarization**: Claude 3.5 Sonnet generates concise, factual summaries
- **Trading Day Detection**: Automatically skips weekends and holidays
- **Telegram Integration**: Reliable message delivery with retry logic
- **Error Handling**: Comprehensive logging and graceful error recovery

## Quick Start

### 1. Environment Setup

Copy the example environment file and configure your tokens:

```bash
cp env_example.txt .env
```

Edit `.env` with your credentials:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
NEWS_API_KEY=your_news_api_key_here
FRED_API_KEY=your_fred_api_key_here
EXTRA_TICKERS=AAPL,MSFT,GOOGL
TIMEZONE=US/Eastern
```

### 2. Installation

#### Option A: Direct Python Installation

```bash
pip install -r requirements.txt
python market_agent.py
```

#### Option B: Docker Deployment

```bash
docker-compose up -d
```

### 3. Getting Telegram Credentials

1. **Bot Token**: Message @BotFather on Telegram to create a new bot
2. **Chat ID**: Add your bot to a group or message it directly, then visit:
   `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`

### 4. Getting Anthropic API Key

1. Visit [Anthropic Console](https://console.anthropic.com/)
2. Create an API key
3. Add it to your `.env` file

### 5. Getting NewsAPI Key (Optional)

1. Visit [NewsAPI Registration](https://newsapi.org/register)
2. Sign up for a free account
3. Copy your API key
4. Add it to your `.env` file as `NEWS_API_KEY`

**Note**: Without a NewsAPI key, the enhanced agent will show "News API key not configured" for news-related queries.

## Configuration

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `TELEGRAM_BOT_TOKEN` | Yes | Your Telegram bot token |
| `TELEGRAM_CHAT_ID` | Yes | Target chat/group ID |
| `ANTHROPIC_API_KEY` | Yes | Anthropic API key for Claude |
| `NEWS_API_KEY` | No | NewsAPI key for financial news (get free at https://newsapi.org/register) |
| `FRED_API_KEY` | No | FRED API key for Treasury yield data (get free at https://fred.stlouisfed.org/docs/api/api_key.html) |
| `EXTRA_TICKERS` | No | Comma-separated additional tickers |
| `TIMEZONE` | No | Timezone (default: US/Eastern) |
| `AGENT_MODE` | No | Agent mode: `standard` (basic market data) or `enhanced` (MCP integration, autonomous research) |

### Supported Tickers

**Core Indexes** (always included):
- `SPY` - S&P 500 ETF
- `QQQ` - NASDAQ 100 ETF
- `VXX` - VIX Volatility ETF
- `SVXY` - Short VIX ETF
- `ARKG` - ARK Genomic Revolution ETF
- `IWM` - Russell 2000 ETF
- Treasury yields sourced from FRED API (1M, 3M, 6M, 1Y, 2Y, 3Y, 5Y, 7Y, 10Y, 20Y, 30Y)

**Additional Tickers**: Add any Yahoo Finance ticker via `EXTRA_TICKERS`

## Usage

### Manual Execution

```bash
python market_agent.py
```

### Docker Deployment

```bash
# Start the service
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the service
docker-compose down
```

### System Service (Linux)

Create `/etc/systemd/system/market-agent.service`:

```ini
[Unit]
Description=Market Agent
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/market-agent
ExecStart=/usr/bin/python3 market_agent.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable market-agent
sudo systemctl start market-agent
```

## Message Format

The agent sends structured messages with:

- **Header**: Timestamp and session type
- **AI Summary**: 7-line factual summary from Claude
- **Takeaway**: Key insight highlighted at the end

Example:
```
📊 Market Pre Summary - 2024-01-15 09:31 ET

S&P 500 opens at 4,750 (+0.2%) with VIX at 18.5 (-5.2%).
NASDAQ 100 shows similar strength at 16,200 (+0.3%).
Volatility indicators suggest calm market conditions.
SVIX at 12.3 indicates low short-term volatility expectations.

Takeaway: Markets opening with modest gains and low volatility.
```

## Logging

Logs are written to:
- Console output
- `market_agent.log` file
- Docker logs (when using Docker)

Log levels: INFO, WARNING, ERROR

## Troubleshooting

### Common Issues

1. **"Missing required environment variables"**
   - Check your `.env` file exists and contains all required variables

2. **"Telegram send failed"**
   - Verify bot token and chat ID
   - Ensure bot is added to the target chat/group

3. **"Error fetching data for ticker"**
   - Check internet connection
   - Verify ticker symbols are valid

4. **"AI summary unavailable"**
   - Verify Anthropic API key is valid
   - Check API quota and billing

### Debug Mode

Set log level to DEBUG for detailed information:

```python
logging.basicConfig(level=logging.DEBUG)
```

## Development

### Project Structure

```
market_agent/
├── market_agent.py      # Main application
├── requirements.txt     # Python dependencies
├── Dockerfile          # Docker configuration
├── docker-compose.yml  # Docker Compose setup
├── env_example.txt     # Environment template
└── README.md          # This file
```

### Adding Features

1. **New Tickers**: Add to `EXTRA_TICKERS` environment variable
2. **Custom Scheduling**: Modify `setup_scheduler()` method
3. **Message Format**: Update `create_market_summary()` method
4. **AI Prompts**: Customize prompts in `generate_summary()` method
