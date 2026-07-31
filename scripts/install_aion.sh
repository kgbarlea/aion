#!/bin/bash
# Aion Framework Installer for Unix/Linux/macOS
# This script creates a secure, sandboxed Aion installation

set -e

echo "========================================"
echo "  Aion Framework Installer"
echo "  Safety-First AI Agent Framework"
echo "========================================"
echo ""

# Configuration
AION_VERSION="1.0.0"
PYTHON_CMD=${PYTHON_CMD:-python3}
INSTALL_DIR=${INSTALL_DIR:-"$HOME/aion"}
WORKSPACE_DIR=${WORKSPACE_DIR:-"$HOME/aion-workspace"}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Helper functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check Python
    if ! command -v $PYTHON_CMD &> /dev/null; then
        log_error "Python 3.10+ not found. Please install Python first."
        exit 1
    fi
    
    PYTHON_VERSION=$($PYTHON_CMD -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    log_info "Found Python $PYTHON_VERSION"
    
    # Check Python version >= 3.10
    $PYTHON_CMD -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" || {
        log_error "Python 3.10+ required. Found $PYTHON_VERSION"
        exit 1
    }
    
    # Check git
    if ! command -v git &> /dev/null; then
        log_error "git not found. Please install git first."
        exit 1
    fi
    
    # Check pip
    if ! $PYTHON_CMD -m pip --version &> /dev/null; then
        log_error "pip not found. Please install pip first."
        exit 1
    }
    
    log_info "All prerequisites met!"
}

# Create installation directory
create_directories() {
    log_info "Creating installation directories..."
    
    mkdir -p "$INSTALL_DIR"
    mkdir -p "$WORKSPACE_DIR"
    
    log_info "Installation directory: $INSTALL_DIR"
    log_info "Workspace directory: $WORKSPACE_DIR"
}

# Clone or update repository
clone_repository() {
    if [ -d "$INSTALL_DIR/.git" ]; then
        log_info "Existing installation found. Updating..."
        cd "$INSTALL_DIR"
        git pull origin main
    else
        log_info "Cloning Aion repository..."
        git clone https://github.com/kgbarlea/aion.git "$INSTALL_DIR"
        cd "$INSTALL_DIR"
    fi
}

# Create virtual environment
setup_venv() {
    log_info "Creating virtual environment..."
    
    if [ -d "$INSTALL_DIR/venv" ]; then
        log_info "Virtual environment exists. Recreating..."
        rm -rf "$INSTALL_DIR/venv"
    fi
    
    $PYTHON_CMD -m venv "$INSTALL_DIR/venv"
    source "$INSTALL_DIR/venv/bin/activate"
    
    log_info "Virtual environment created at $INSTALL_DIR/venv"
}

# Install dependencies
install_dependencies() {
    log_info "Installing dependencies..."
    
    pip install --upgrade pip
    pip install -r "$INSTALL_DIR/requirements.txt"
    
    log_info "Dependencies installed successfully!"
}

# Configure environment
configure_environment() {
    log_info "Configuring environment..."
    
    ENV_FILE="$INSTALL_DIR/.env"
    
    if [ ! -f "$ENV_FILE" ]; then
        cp "$INSTALL_DIR/env.example" "$ENV_FILE"
        log_info "Created .env file from template"
    else
        log_info ".env file already exists. Skipping."
    fi
    
    # Set workspace path
    sed -i.bak "s|WORKSPACE_PATH=.*|WORKSPACE_PATH=$WORKSPACE_DIR|" "$ENV_FILE"
    rm -f "$ENV_FILE.bak"
    
    log_info "Environment configured!"
}

# Create wrapper script
create_wrapper() {
    log_info "Creating launcher script..."
    
    LAUNCHER="$INSTALL_DIR/aion"
    cat > "$LAUNCHER" << EOF
#!/bin/bash
# Aion Framework Launcher

SCRIPT_DIR="\$(cd "\$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
source "\$SCRIPT_DIR/venv/bin/activate"
cd "\$SCRIPT_DIR"
exec python main.py "\$@"
EOF
    
    chmod +x "$LAUNCHER"
    
    log_info "Launcher created at $LAUNCHER"
}

# Print success message
print_success() {
    echo ""
    echo "========================================"
    echo "  Installation Complete!"
    echo "========================================"
    echo ""
    echo "Next steps:"
    echo "  1. Edit $INSTALL_DIR/.env with your API keys"
    echo "  2. Run: $INSTALL_DIR/aion"
    echo "  3. Access WebUI at: http://localhost:7860"
    echo ""
    echo "Documentation: https://github.com/kgbarlea/aion"
    echo ""
    echo "Safety features enabled:"
    echo "  ✓ Workspace sandboxing"
    echo "  ✓ Input validation"
    echo "  ✓ Audit logging"
    echo "  ✓ Principle checking"
    echo "  ✓ Memory isolation"
    echo ""
}

# Main installation flow
main() {
    check_prerequisites
    create_directories
    clone_repository
    setup_venv
    install_dependencies
    configure_environment
    create_wrapper
    print_success
}

# Run installation
main "$@"
