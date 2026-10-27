FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY agent ./agent
COPY model_service ./model_service
COPY data ./data
CMD ["uvicorn", "api:app", "--app-dir", "agent", "--host", "0.0.0.0", "--port", "18080"]
