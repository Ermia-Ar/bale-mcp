FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    BALE_MCP_DB=/data/messages.db \
    BALE_MCP_FILES_DIR=/data/files \
    BALE_MCP_SEND_DIRS=/data/files \
    BALE_MCP_TRANSPORT=streamable-http \
    BALE_MCP_HOST=0.0.0.0 \
    BALE_MCP_PORT=8000

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src

RUN python -m pip install --no-cache-dir . \
    && mkdir -p /data/files \
    && useradd --create-home --uid 10001 bale \
    && chown -R bale:bale /app /data

USER bale

VOLUME ["/data"]
EXPOSE 8000

ENTRYPOINT ["bale-mcp"]
