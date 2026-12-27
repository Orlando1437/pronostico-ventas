FROM python:3.14-slim

# LightGBM necesita la librería de OpenMP, que la imagen slim no trae.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ .

# Sin permisos de administrador dentro del contenedor.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# Con todos los núcleos, LightGBM en Docker (WSL2) es varias veces más lento por la contención de hilos.
ENV OMP_NUM_THREADS=4

EXPOSE 8000
# Al arrancar: migraciones pendientes, carga de datos si la base está vacía y la API.
CMD ["sh", "-c", "alembic upgrade head && python cargar_datos.py && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
