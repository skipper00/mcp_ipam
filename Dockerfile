FROM python:3.12-slim

WORKDIR /app

# dipendenze
COPY app/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# codice
COPY app /app

ENV MCP_HOST=127.0.0.1
ENV MCP_PORT=8000

EXPOSE 8000

CMD ["python", "server.py"]
