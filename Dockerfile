FROM python:3.11-slim

WORKDIR /app
RUN useradd -m -u 1000 appuser

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bpo_pipeline.py test_bpo_pipeline.py ./
USER appuser

CMD ["pytest", "test_bpo_pipeline.py", "-v"]
