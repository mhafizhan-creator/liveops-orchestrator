FROM python:3.11-slim-bookworm
WORKDIR /app
RUN mkdir -p src/liveops && touch src/liveops/__init__.py
COPY . .
RUN pip install --no-cache-dir -r requirements.txt || true
USER appuser
CMD ["python", "-m", "liveops.main"]
