FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/pyproject.toml ./backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend ./backend
ENV PYTHONPATH=/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 10000
CMD ["sh", "-c", "uvicorn backend.api.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
