FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY registry/ /app/registry/
COPY validation_service/ /app/validation_service/

ENV VALIDATION_REGISTRY_PATH=/app/registry
ENV PYTHONPATH=/app

EXPOSE 8080

CMD ["uvicorn", "validation_service.main:app", "--host", "0.0.0.0", "--port", "8080"]
