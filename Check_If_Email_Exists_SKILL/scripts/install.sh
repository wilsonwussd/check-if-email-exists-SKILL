#!/usr/bin/env bash
#
# install.sh — Build check-if-email-exists CLI from source
# Idempotent: safe to run multiple times; skips if binary already exists.
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BINARY="${SCRIPT_DIR}/check_if_email_exists"
BUILD_DIR="${HOME}/.openclaw/check-if-email-exists-build"
REPO_URL="https://github.com/reacherhq/check-if-email-exists.git"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

info()  { echo -e "${BLUE}[INFO]${NC}  $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; }

# Check if already installed
if [ -f "${BINARY}" ] && "${BINARY}" --version >/dev/null 2>&1; then
    VERSION=$("${BINARY}" --version 2>/dev/null || echo "unknown")
    ok "Already installed: ${BINARY}"
    ok "Version: ${VERSION}"
    echo ""
    echo "To reinstall, remove the binary first:"
    echo "  rm ${BINARY}"
    exit 0
fi

# Check Rust toolchain
if ! command -v rustc &>/dev/null; then
    error "Rust toolchain not found. Install Rust first:"
    echo "  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"
    exit 1
fi

if ! command -v cargo &>/dev/null; then
    error "cargo not found. Check your Rust installation."
    exit 1
fi

ok "Rust: $(rustc --version)"
ok "Cargo: $(cargo --version)"

# Clone / update source
info "Preparing source code..."

if [ -d "${BUILD_DIR}/.git" ]; then
    info "Source already cloned, pulling latest..."
    cd "${BUILD_DIR}"
    git pull --ff-only 2>/dev/null || git checkout -- . && git pull --ff-only 2>/dev/null || true
else
    info "Cloning repository..."
    rm -rf "${BUILD_DIR}"
    git clone --depth 1 "${REPO_URL}" "${BUILD_DIR}"
    cd "${BUILD_DIR}"
fi

# Build
info "Building check-if-email-exists-cli in release mode..."
info "This may take a few minutes on first build..."
echo ""

cargo build --release -p check-if-email-exists-cli 2>&1 | tail -20

BUILT_BINARY="${BUILD_DIR}/target/release/check_if_email_exists"

if [ ! -f "${BUILT_BINARY}" ]; then
    error "Build completed but binary not found at ${BUILT_BINARY}"
    exit 1
fi

# Install
info "Installing binary to ${BINARY}..."
cp "${BUILT_BINARY}" "${BINARY}"
chmod +x "${BINARY}"

VERSION=$("${BINARY}" --version 2>/dev/null || echo "unknown")

echo ""
ok "Installation complete!"
ok "Binary: ${BINARY}"
ok "Version: ${VERSION}"
echo ""
echo "Usage:"
echo "  uv run python ${SCRIPT_DIR}/verify.py user@example.com"
