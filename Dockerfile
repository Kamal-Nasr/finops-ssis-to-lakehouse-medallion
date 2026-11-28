FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

# Install Java 21 JRE headless for PySpark execution
RUN apt-get update && apt-get install -y --no-install-recommends \
    openjdk-21-jre-headless \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml /app/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir deltalake duckdb pandas pandera pyarrow pyspark delta-spark pyyaml

COPY src /app/src
RUN pip install --no-cache-dir --no-deps -e .

ENTRYPOINT ["python", "-m", "finops_lakehouse.cli"]
CMD ["run"]
