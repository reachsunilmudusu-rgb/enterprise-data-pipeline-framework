FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml requirements.txt ./
COPY src/ src/
COPY examples/ examples/

RUN pip install --no-cache-dir -e ".[dev]"

CMD ["python", "examples/sample_pipeline.py"]
