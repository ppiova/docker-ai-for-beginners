# syntax=docker/dockerfile:1

# The answer service of lesson 12. Standard library only: nothing to install.
# The FAQs come from the sample app, through the `faqs` build context in compose.yaml.
FROM python:3.15-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /srv
COPY server.py ./
COPY --from=faqs faqs.json ./
RUN useradd --create-home --uid 10001 appuser
USER appuser
EXPOSE 8080
CMD ["python", "server.py"]
