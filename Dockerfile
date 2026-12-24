FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m forge
COPY testforge testforge
COPY fixtures fixtures
COPY static static
USER forge
EXPOSE 8000
CMD ["uvicorn","testforge.app:app","--host","0.0.0.0","--port","8000"]
