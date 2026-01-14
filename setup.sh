#!/bin/bash
# SmaugNode Setup Script with uv

echo "🔥 SmaugNode Setup - Remote GPU Compute Service"
echo "=============================================="

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
cd "$SCRIPT_DIR"

# Check if running on Smaug or Mac Mini
HOSTNAME=$(hostname)
if [[ "$HOSTNAME" == *"smaug"* ]] || [[ "$HOSTNAME" == *"Smaug"* ]]; then
    DEPLOYMENT_TYPE="smaug"
    echo "🐉 Detected Smaug GPU workstation"
else
    DEPLOYMENT_TYPE="local"
    echo "💻 Detected local development environment: $HOSTNAME"
fi

# Install uv if not present
if ! command -v uv &> /dev/null; then
    echo "📦 Installing uv (fast Python package manager)..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    
    # Add uv to PATH for current session
    export PATH="$HOME/.cargo/bin:$PATH"
    
    # Verify installation
    if ! command -v uv &> /dev/null; then
        echo "❌ Failed to install uv. Please install manually:"
        echo "   curl -LsSf https://astral.sh/uv/install.sh | sh"
        exit 1
    fi
fi

echo "✅ Using uv version: $(uv --version)"

# Check Python version
PYTHON_VERSION=$(uv run python --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
REQUIRED_VERSION="3.8"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "❌ Python $REQUIRED_VERSION or higher required. Found: $PYTHON_VERSION"
    exit 1
fi

echo "✅ Python version: $PYTHON_VERSION"

# Create virtual environment with uv if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment with uv..."
    uv venv .venv --python python3
fi

echo "🔧 Activating virtual environment..."
source .venv/bin/activate

# Install dependencies with uv
echo "📚 Installing Python dependencies with uv..."
uv pip install -r requirements.txt

# Check for system-specific dependencies
if [ "$DEPLOYMENT_TYPE" = "smaug" ]; then
    echo "🔍 Checking Smaug-specific dependencies..."
    
    # Check NVIDIA drivers
    if command -v nvidia-smi &> /dev/null; then
        echo "✅ NVIDIA GPU detected:"
        nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader
    else
        echo "⚠️  Warning: nvidia-smi not found. GPU functionality may be limited."
    fi
    
    # Check Ollama
    if command -v ollama &> /dev/null; then
        echo "✅ Ollama detected:"
        echo "Available models:"
        ollama list | head -5
    else
        echo "⚠️  Warning: Ollama not found. Install with:"
        echo "   curl -fsSL https://ollama.ai/install.sh | sh"
    fi
    
    # Check Redis
    if systemctl is-active --quiet redis-server || systemctl is-active --quiet redis; then
        echo "✅ Redis is running"
    else
        echo "⚠️  Warning: Redis not running. Start with:"
        echo "   sudo systemctl start redis-server"
    fi
else
    echo "🔍 Local development environment detected"
    echo "   - GPU functionality will be limited"
    echo "   - Use this for development and testing"
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p logs
mkdir -p config
mkdir -p data
mkdir -p /tmp/smaugnode/tasks
mkdir -p /tmp/smaugnode/python_tasks
mkdir -p ~/.smaugnode/scripts

# Set up configuration files if they don't exist
if [ ! -f "config/service_config.yaml" ]; then
    echo "⚙️  Creating default service configuration..."
    cat > config/service_config.yaml << 'EOF'
service:
  host: "0.0.0.0"
  port: 8200
  workers: 1
  reload: false

security:
  jwt_secret_key: "${JWT_SECRET_KEY:-change_this_in_production}"
  jwt_algorithm: "HS256"
  jwt_expiration_hours: 24
  
gpu:
  max_memory_mb: 12288
  max_concurrent_tasks: 4
  memory_buffer_mb: 4096

tasks:
  sync_threshold_seconds: 25
  default_timeout_seconds: 300
  cleanup_interval_seconds: 60

logging:
  level: "INFO"
  format: "json"
  file: "logs/smaugnode.log"
EOF
fi

# Generate JWT secret if not exists
if [ ! -f ".env" ]; then
    echo "🔑 Generating JWT secret..."
    JWT_SECRET=$(uv run python -c "import secrets; print(secrets.token_urlsafe(32))")
    echo "JWT_SECRET_KEY=$JWT_SECRET" > .env
    echo "SMAUGNODE_ENV=development" >> .env
    echo "✅ Created .env file with JWT secret"
fi

# Set up systemd service for Smaug deployment
if [ "$DEPLOYMENT_TYPE" = "smaug" ]; then
    echo "🔧 Setting up systemd service..."
    
    SERVICE_FILE="/etc/systemd/system/smaugnode.service"
    USER=$(whoami)
    WORKING_DIR=$(pwd)
    
    sudo tee "$SERVICE_FILE" > /dev/null << EOF
[Unit]
Description=SmaugNode GPU Compute Service
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$WORKING_DIR
Environment=PATH=$WORKING_DIR/.venv/bin:/home/$USER/.cargo/bin:/usr/local/bin:/usr/bin
EnvironmentFile=$WORKING_DIR/.env
ExecStart=$WORKING_DIR/.venv/bin/python run.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    sudo systemctl daemon-reload
    sudo systemctl enable smaugnode
    echo "✅ Systemd service configured"
fi

# Run tests to verify installation
echo "🧪 Running basic tests..."
if uv run pytest tests/test_basic.py -v --tb=short > /dev/null 2>&1; then
    echo "✅ Basic tests passed"
else
    echo "⚠️  Some tests failed. Run 'uv run pytest tests/ -v' for details"
fi

echo ""
echo "🎉 SmaugNode setup complete!"
echo ""

if [ "$DEPLOYMENT_TYPE" = "smaug" ]; then
    echo "🐉 Smaug GPU Node Ready:"
    echo "   Start service: sudo systemctl start smaugnode"
    echo "   Check status:  sudo systemctl status smaugnode"
    echo "   View logs:     journalctl -u smaugnode -f"
    echo "   Health check:  curl http://localhost:8200/health"
else
    echo "💻 Local Development Ready:"
    echo "   Start service: uv run python run.py"
    echo "   Run tests:     uv run pytest tests/ -v"
    echo "   Health check:  curl http://localhost:8200/health"
fi

echo ""
echo "📚 Next steps:"
echo "   1. Review config/service_config.yaml"
echo "   2. Check ENGINEERING_SPECIFICATION.md for full documentation"
echo "   3. Run integration tests with Nexus_3"
echo ""
echo "💡 Tip: Use 'uv pip list' to see installed packages"
echo "        Use 'uv pip install <package>' to add new dependencies"
echo ""
echo "🔥 Ready to bring GPU power to distributed AI orchestration!"
