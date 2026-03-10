FROM mcr.microsoft.com/playwright/python:v1.58.0-noble

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY src ./src
COPY docs ./docs
COPY tests ./tests

RUN python -m pip install --no-cache-dir -e .

EXPOSE 8000

CMD ["uvicorn", "transparency_portal.main:app", "--host", "0.0.0.0", "--port", "8000"]

