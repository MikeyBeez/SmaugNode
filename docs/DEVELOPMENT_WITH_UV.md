# SmaugNode Development with uv

## Quick Start with uv

### Install uv (if not already installed)
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Setup and Run
```bash
# Run the setup script (now uses uv)
./setup.sh

# Or manually:
uv venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -r requirements.txt

# Run the service
uv run python run.py

# Run tests
uv run pytest tests/ -v

# Quick test
uv run python test_service.py
```

## Using the Makefile

The project includes a Makefile with uv-powered commands:

```bash
make help        # Show all available commands
make install     # Install dependencies with uv
make dev         # Install with dev dependencies
make test        # Run tests
make run         # Start the service
make dev-run     # Start in development mode (auto-reload)
make format      # Format code with black and isort
make lint        # Run linters
make deploy      # Deploy to Smaug
make clean       # Clean temporary files
```

## Development Workflow with uv

### Adding Dependencies
```bash
# Add a production dependency
uv pip install fastapi
uv pip freeze | grep fastapi >> requirements.txt

# Or update pyproject.toml and regenerate requirements
uv pip compile pyproject.toml -o requirements.txt
```

### Creating Test Environments
```bash
# Create a fresh test environment
uv venv test-env --python python3.11
source test-env/bin/activate
uv pip install -r requirements.txt
```

### Running Scripts
```bash
# Always use uv run to ensure correct environment
uv run python scripts/any_script.py
uv run jupyter lab
uv run ipython
```

## Why uv?

1. **Speed**: 10-100x faster than pip for creating virtual environments and installing packages
2. **Reproducibility**: Consistent environments across machines
3. **Simplicity**: Single tool for virtual environments and package management
4. **Compatibility**: Works with existing requirements.txt and pyproject.toml files

## Deployment with uv

The deployment script automatically installs uv on Smaug if not present:

```bash
# Deploy to Smaug
make deploy

# Or manually
./scripts/deploy_to_smaug.sh
```

## Troubleshooting

### uv Command Not Found
```bash
# Add to your shell profile
export PATH="$HOME/.cargo/bin:$PATH"

# Or reinstall
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Virtual Environment Issues
```bash
# Remove and recreate
rm -rf .venv
uv venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

### Performance Tips
- Use `uv pip sync requirements.txt` for exact reproduction
- Use `uv pip compile` for locked dependencies
- Use `--system` flag to install globally (not recommended)

## CI/CD with uv

Example GitHub Actions workflow:

```yaml
- name: Install uv
  uses: astral-sh/setup-uv@v1
  
- name: Setup Python
  run: uv venv .venv
  
- name: Install dependencies
  run: uv pip install -r requirements.txt
  
- name: Run tests
  run: uv run pytest
```

## Links

- [uv Documentation](https://github.com/astral-sh/uv)
- [uv vs pip Benchmarks](https://github.com/astral-sh/uv#benchmarks)
- [Python Packaging Guide](https://packaging.python.org/)
