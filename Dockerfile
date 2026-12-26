FROM python:3.13-slim

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app

# La aplicación no necesita permisos de administrador.
RUN useradd --create-home usuario && mkdir -p datos && chown usuario datos
USER usuario

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
