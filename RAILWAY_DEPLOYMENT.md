# Railway Deployment Guide

This guide will help you deploy your Telegram Market Agent to Railway for production use.

## Prerequisites

1. **Railway Account**: Sign up at [railway.app](https://railway.app)
2. **GitHub Repository**: Your code should be in a GitHub repository
3. **Environment Variables**: You'll need the following environment variables:
   - `TELEGRAM_BOT_TOKEN`: Your Telegram bot token
   - `TELEGRAM_CHAT_ID`: Your Telegram chat ID
   - `ANTHROPIC_API_KEY`: Your Anthropic API key
   - `TIMEZONE`: (Optional) Default is "US/Eastern"
   - `EXTRA_TICKERS`: (Optional) Comma-separated list of additional tickers

## Deployment Steps

### 1. Connect to Railway

1. Go to [railway.app](https://railway.app) and sign in
2. Click "New Project"
3. Select "Deploy from GitHub repo"
4. Choose your repository containing the market agent code

### 2. Configure Environment Variables

In your Railway project dashboard:

1. Go to the "Variables" tab
2. Add the following environment variables:

```
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
TIMEZONE=US/Eastern
EXTRA_TICKERS=AAPL,MSFT,GOOGL
```

### 3. Deploy

1. Railway will automatically detect the `railway.json` configuration
2. It will build using the Dockerfile
3. The deployment will start automatically

### 4. Monitor Your Deployment

1. Check the "Deployments" tab to see build logs
2. Monitor the "Logs" tab for application output
3. Your bot should start running and begin sending scheduled market summaries

## Configuration Files

The following files are configured for Railway deployment:

- **`railway.json`**: Railway-specific configuration
- **`Dockerfile`**: Container configuration optimized for Railway
- **`Procfile`**: Process definition for Railway
- **`requirements.txt`**: Python dependencies including gunicorn

## Features

Your deployed bot will:

1. **Automated Scheduling**: Send market summaries at:
   - 9:33 AM ET (Market Open)
   - 9:45 AM ET (Mid-Morning Update)
   - 11:11 AM ET (Midday Update)
   - 3:59 PM ET (Market Close)

2. **Manual Commands**: Use `/now` command in Telegram for immediate summaries

3. **Trading Day Detection**: Only sends summaries on actual trading days

4. **Error Handling**: Robust error handling and retry logic

## Monitoring

- **Logs**: Check Railway dashboard logs for debugging
- **Health**: The bot will log its status and any errors
- **Telegram**: Test with `/now` command to verify functionality

## Troubleshooting

### Common Issues:

1. **Environment Variables**: Ensure all required variables are set
2. **API Keys**: Verify your Telegram bot token and Anthropic API key are valid
3. **Timezone**: Check that TIMEZONE is set correctly for your region
4. **Logs**: Check Railway logs for specific error messages

### Testing:

1. Send `/now` command to your bot in Telegram
2. Check Railway logs for any errors
3. Verify market data is being fetched correctly

## Scaling

Railway will automatically handle:
- Container restarts on failure
- Resource allocation
- Network connectivity

Your bot will run continuously and restart automatically if it crashes.

## Cost

Railway offers a free tier with:
- $5 in credits per month
- Sufficient for a single bot deployment
- Automatic scaling based on usage

For production use, consider upgrading to a paid plan for better reliability and support.
