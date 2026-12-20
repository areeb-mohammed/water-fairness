FROM python:3.11-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends make \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home waterfairness
COPY --chown=waterfairness:waterfairness . .
USER waterfairness
RUN make setup
ENV WF_HOST=0.0.0.0 WF_READ_ONLY=1
EXPOSE 8000
CMD ["make", "demo"]
