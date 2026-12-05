FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

RUN git clone https://github.com/pallets/click.git /app \
    && git -C /app checkout --detach 08b803cf32ceb2ae6a772c62d5da42757a897d44 \
    && pip install --no-cache-dir --no-deps --no-build-isolation -e /app

WORKDIR /app
