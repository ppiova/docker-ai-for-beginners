# syntax=docker/dockerfile:1

# The ticket server of lesson 10. Standard library only: nothing to install.
FROM python:3.15-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /srv
COPY server.py tickets.json ./
RUN useradd --create-home --uid 10001 appuser
USER appuser
EXPOSE 8765
CMD ["python", "server.py"]
