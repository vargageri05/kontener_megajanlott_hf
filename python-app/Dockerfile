FROM python:3.12-slim

LABEL org.opencontainers.image.source="https://github.com/vargageri05/kontener_megajanlott_hf"

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

ENV APP_MODE=server
EXPOSE 5000

CMD ["python", "-u", "app.py"]
