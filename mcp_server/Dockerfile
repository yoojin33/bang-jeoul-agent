FROM python:3.11-slim

ENV FASTMCP_HOST=0.0.0.0

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . ./mcp_server/

EXPOSE 8000

CMD ["python", "mcp_server/server.py"]