FROM python:3.12-slim
WORKDIR /app
COPY prompt_diff.py /app/
ENTRYPOINT ["python3", "/app/prompt_diff.py", "mcp"]
