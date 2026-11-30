FROM python:3.11-slim-bookworm
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY game.py dashboard.py catalog.py ./
COPY templates templates
COPY static static
CMD ["python","game.py"]
