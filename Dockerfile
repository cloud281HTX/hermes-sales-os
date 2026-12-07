FROM python:3.11-slim

# Security: run as non-root user
RUN useradd --create-home --shell /bin/bash appuser
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=appuser:appuser . .
USER appuser

# VERIFY: Replace entrypoint with your installed Hermes Agent CLI command
CMD ["python", "-m", "pytest", "-q"]
