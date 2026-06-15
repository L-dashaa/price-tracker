# Slim Python base keeps the final image small.
FROM python:3.12-slim

# Don't write .pyc files; stream logs immediately (important in containers).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first so this layer is cached unless requirements change.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code.
COPY tracker/ ./tracker/
COPY main.py entrypoint.sh ./
RUN chmod +x entrypoint.sh

# Run as a non-root user for security. The data dir is created and owned by
# that user so a named volume mounted here inherits writable permissions.
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app
USER appuser

ENTRYPOINT ["./entrypoint.sh"]
# Default arguments passed to main.py (overridable in docker-compose `command`).
CMD ["--pages", "1", "--export"]
