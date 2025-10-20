FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY market_agent.py .
COPY enhanced_market_agent.py .
COPY mcp_client.py .
COPY mcp_server.py .
COPY agentive_engine.py .
COPY railway_test.py .
COPY check_env.py .
COPY run_with_fallback.py .

# Create logs directory
RUN mkdir -p /app/logs

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV PORT=8000

# Expose port for Railway
EXPOSE 8000

# Run the application
CMD ["python", "run_with_fallback.py"]
