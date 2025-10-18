# Market Agent - Telegram + Yahoo Finance + Claude MCP

An MCP-style agent that automates twice-daily market summaries for major indexes (SPX, NDX, VIX, SVIX) and delivers concise alerts via Telegram. Combines Yahoo Finance data, Claude LLM summarization, and scheduled messaging for reliable, low-noise market insights.

## Features

- **Automated Scheduling**: Runs at market open (9:31 ET) and close (16:01 ET)
- **Core Index Tracking**: SPX, NDX, VIX, SVIX with optional additional tickers
- **AI Summarization**: Claude 3.5 Sonnet generates concise, factual summaries
- **Trading Day Detection**: Automatically skips weekends and holidays
- **Telegram Integration**: Reliable message delivery with retry logic
- **Error Handling**: Comprehensive logging and graceful error recovery

