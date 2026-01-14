# Makefile for SmaugNode
# Uses uv for fast Python operations

.PHONY: help install dev test run clean deploy

# Default target
help:
	@echo "SmaugNode Development Commands"
	@echo "=============================="
	@echo "make install    - Install dependencies with uv"
	@echo "make dev        - Install with dev dependencies"
	@echo "make test       - Run tests with pytest"
	@echo "make run        - Start the service"
	@echo "make clean      - Clean up temporary files"
	@echo "make deploy     - Deploy to Smaug"
	@echo "make format     - Format code with black and isort"
	@echo "make lint       - Run linters"

# Install production dependencies
install:
	@echo "📦 Installing dependencies with uv..."
	@uv pip install -r requirements.txt

# Install with development dependencies
dev:
	@echo "📦 Installing all dependencies with uv..."
	@uv pip install -e ".[dev,test]"

# Run tests
test:
	@echo "🧪 Running tests..."
	@uv run pytest tests/ -v

# Run specific test file
test-file:
	@echo "🧪 Running specific test..."
	@uv run pytest $(FILE) -v

# Start the service
run:
	@echo "🚀 Starting SmaugNode..."
	@uv run python run.py

# Run in development mode with auto-reload
dev-run:
	@echo "🚀 Starting SmaugNode in development mode..."
	@SMAUGNODE_ENV=development uv run python run.py

# Clean up temporary files
clean:
	@echo "🧹 Cleaning up..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@rm -rf .pytest_cache
	@rm -rf .mypy_cache
	@rm -rf .coverage
	@rm -rf htmlcov
	@rm -rf dist
	@rm -rf build
	@rm -rf *.egg-info

# Format code
format:
	@echo "✨ Formatting code..."
	@uv run black src/ tests/
	@uv run isort src/ tests/

# Run linters
lint:
	@echo "🔍 Running linters..."
	@uv run ruff check src/ tests/
	@uv run mypy src/ --ignore-missing-imports

# Check code quality
quality: format lint test
	@echo "✅ Code quality checks passed!"

# Deploy to Smaug
deploy:
	@echo "🚀 Deploying to Smaug..."
	@echo "Syncing files to Smaug..."
	@rsync -avz --exclude='.venv' --exclude='__pycache__' --exclude='.pytest_cache' \
		--exclude='logs' --exclude='.env' \
		./ bard@192.168.12.174:~/Code/SmaugNode/
	@echo "Running setup on Smaug..."
	@ssh bard@192.168.12.174 "cd ~/Code/SmaugNode && ./setup.sh"
	@echo "✅ Deployment complete!"

# Check service health
health:
	@echo "🏥 Checking service health..."
	@curl -s http://localhost:8200/health | jq '.' || echo "Service not running"

# View logs
logs:
	@echo "📜 Viewing logs..."
	@tail -f logs/smaugnode.log 2>/dev/null || echo "No logs found"

# Generate JWT token for testing
token:
	@echo "🔑 Generating test JWT token..."
	@uv run python -c "from src.smaugnode.utils.auth import create_service_token; print(create_service_token())"

# Quick test of the service
quick-test:
	@echo "🧪 Running quick service test..."
	@uv run python test_service.py

# Update dependencies
update-deps:
	@echo "📦 Updating dependencies..."
	@uv pip compile pyproject.toml -o requirements.txt --upgrade

# Create directories
setup-dirs:
	@echo "📁 Creating directories..."
	@mkdir -p logs config data /tmp/smaugnode/tasks /tmp/smaugnode/python_tasks

# Full setup
setup: setup-dirs install
	@echo "✅ Setup complete!"

# Development setup
dev-setup: setup-dirs dev
	@echo "✅ Development setup complete!"
