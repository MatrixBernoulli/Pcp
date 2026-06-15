FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY scripts ./scripts

EXPOSE 8000

# Usuario no root.
RUN useradd -m pcp && chown -R pcp:pcp /app
USER pcp

CMD ["uvicorn", "pcp.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
