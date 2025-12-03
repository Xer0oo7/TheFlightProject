.PHONY: help install test lint format clean docker-up docker-down docker-logs train predict ui

help:
	@echo "Flight Safety Alert - Available commands:"
	@echo "  make install         - Install dependencies"
	@echo "  make test           - Run unit tests"
	@echo "  make lint           - Run code linting (flake8)"
	@echo "  make format         - Format code with black and isort"
	@echo "  make clean          - Clean up cache and artifacts"
	@echo "  make train          - Train the ML model"
	@echo "  make docker-up      - Start Docker containers"
	@echo "  make docker-down    - Stop Docker containers"
	@echo "  make docker-logs    - Show Docker logs"
	@echo "  make api            - Run API locally"
	@echo "  make ui             - Run Streamlit UI locally"

install:
	pip install -r requirements.txt

test:
	pytest tests/ -v --cov=src --cov-report=term-missing

lint:
	flake8 src tests --max-line-length=120

format:
	black src tests --line-length=120
	isort src tests --profile black --line-length=120

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .coverage htmlcov .mypy_cache
	rm -rf src/models/artifacts/model.joblib

train:
	python src/models/train.py

predict:
	python src/models/predict.py

docker-up:
	docker-compose up --build

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f api

api:
	uvicorn src.app.api:app --host 127.0.0.1 --port 8000 --reload

ui:
	streamlit run src/web/ui.py --logger.level=info
