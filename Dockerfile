FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# The two MALLOC lines give memory back right away. A free computer has only half a gigabyte.
ENV PYTHONUNBUFFERED=1 MALLOC_MMAP_THRESHOLD_=262144 MALLOC_TRIM_THRESHOLD_=262144
EXPOSE 8080
CMD exec gunicorn --workers 1 --threads 8 --timeout 0 --bind 0.0.0.0:${PORT:-8080} app:app
