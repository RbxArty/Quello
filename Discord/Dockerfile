FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first so this layer is cached
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all root-level Python modules (includes audit.py, permissions.py)
COPY *.py ./
COPY commands/ ./commands/
COPY locales/ ./locales/
COPY core/ ./core/
# Generated achievement banners served by the Dashboard API and attached to DMs
COPY assets/ ./assets/

# Run as non-root user; pre-create the data dir so the
# named volume inherits correct ownership on first mount
RUN useradd --create-home botuser \
    && mkdir -p /app/data \
    && chown -R botuser:botuser /app
USER botuser

CMD ["python", "bot.py"]
