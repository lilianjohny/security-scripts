FROM cgr.dev/chainguard/python:latest-dev AS builder
WORKDIR /app
RUN python -m venv /app/venv
COPY requirements.txt .
RUN /app/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM cgr.dev/chainguard/python:latest@sha256:1ccdc81a814b6a13da65351931e0c3c92ebf41d7d300388c2d195c64e05572a7
WORKDIR /app
COPY --from=builder /app/venv /app/venv
COPY app.py .
ENV PATH="/app/venv/bin:$PATH"
USER 65532
EXPOSE 8000
ENTRYPOINT ["python", "app.py"]
