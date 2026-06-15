.PHONY: help install test sim api lint docker-build docker-up

PY ?= python3

help:
	@echo "Targets disponibles:"
	@echo "  make install      Instala dependencias (incluye dev)"
	@echo "  make test         Corre la suite de pruebas"
	@echo "  make sim          Ejecuta la simulación de operaciones (1000 ops)"
	@echo "  make api          Levanta la API en http://localhost:8000 (docs en /docs)"
	@echo "  make docker-build Construye la imagen Docker"
	@echo "  make docker-up    Levanta la API con docker compose"

install:
	$(PY) -m pip install -e ".[dev]"

test:
	$(PY) -m pytest

sim:
	$(PY) scripts/run_simulation.py 1000 2026

api:
	PYTHONPATH=src $(PY) -m uvicorn pcp.api.app:app --reload --port 8000

docker-build:
	docker build -t pcp-iniciador:latest .

docker-up:
	docker compose up --build
