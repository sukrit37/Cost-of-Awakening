FROM python:3.11-slim
WORKDIR /app
COPY benchmark.py /app/benchmark.py
COPY transferlab /app/transferlab
COPY configs /app/configs
COPY tests /app/tests
USER 65534:65534
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENTRYPOINT ["python", "/app/benchmark.py"]
