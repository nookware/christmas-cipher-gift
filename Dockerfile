FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY templates templates
COPY images images

RUN useradd --create-home app
USER app

EXPOSE 5000

# Optional: BASE_URL=https://xmas.example.org (or the legacy IP=<address>)
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
