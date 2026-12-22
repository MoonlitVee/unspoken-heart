FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 AFFECT_DB_PATH=/data/affect.sqlite3 MCP_HOST=0.0.0.0 MCP_PORT=8000
WORKDIR /app
COPY affect-desire-engine /app/affect-desire-engine
COPY aru-mcp-adapter /app/aru-mcp-adapter
RUN pip install --no-cache-dir /app/affect-desire-engine /app/aru-mcp-adapter
RUN mkdir -p /data
VOLUME ["/data"]
EXPOSE 8000
CMD ["aru-affect-mcp"]
