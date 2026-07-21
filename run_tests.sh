#!/bin/bash
echo "Running tests..."
docker compose exec app pytest tests/ -v --cov=app --cov-report=term-missing
