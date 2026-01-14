#!/bin/bash
# Deploy SmaugNode to Smaug using uv

echo "🚀 Deploying SmaugNode to Smaug"
echo "================================"

# Configuration
REMOTE_HOST="bard@192.168.12.174"
REMOTE_PATH="~/Code/SmaugNode"
LOCAL_PATH="."

# Files to exclude from sync
EXCLUDE_PATTERNS=(
    ".venv"
    "__pycache__"
    "*.pyc"
    ".pytest_cache"
    ".mypy_cache"
    ".coverage"
    "htmlcov"
    "logs/*"
    ".env"
    ".git"
    ".idea"
    ".vscode"
)

# Build exclude arguments for rsync
EXCLUDE_ARGS=""
for pattern in "${EXCLUDE_PATTERNS[@]}"; do
    EXCLUDE_ARGS="$EXCLUDE_ARGS --exclude=$pattern"
done

echo "📦 Syncing files to Smaug..."
rsync -avz --delete $EXCLUDE_ARGS "$LOCAL_PATH/" "$REMOTE_HOST:$REMOTE_PATH/"

if [ $? -ne 0 ]; then
    echo "❌ Failed to sync files"
    exit 1
fi

echo "✅ Files synced successfully"

echo "🔧 Running setup on Smaug..."
ssh "$REMOTE_HOST" << 'EOF'
cd ~/Code/SmaugNode

# Install uv if not present
if ! command -v uv &> /dev/null; then
    echo "Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
fi

# Run setup
echo "Running setup.sh..."
chmod +x setup.sh
./setup.sh

# Check if setup was successful
if [ $? -eq 0 ]; then
    echo "✅ Setup completed successfully"
    
    # Show service status
    echo ""
    echo "📋 Service Information:"
    echo "   Start service: sudo systemctl start smaugnode"
    echo "            OR: uv run python run.py"
    echo "   Check health: curl http://localhost:8200/health"
    echo ""
else
    echo "❌ Setup failed"
    exit 1
fi
EOF

if [ $? -eq 0 ]; then
    echo ""
    echo "🎉 Deployment successful!"
    echo ""
    echo "📡 Test connection from local machine:"
    echo "   curl http://192.168.12.174:8200/health"
    echo ""
    echo "🔥 SmaugNode is ready on Smaug!"
else
    echo "❌ Deployment failed"
    exit 1
fi
