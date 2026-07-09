#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# ORACLE V3.0 — LiteLLM Bedrock Proxy Startup Script
# Starts the OpenAI-compatible proxy at localhost:8080
# ─────────────────────────────────────────────────────────────
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CONFIG="$SCRIPT_DIR/litellm_config.yaml"
PORT=8080

# Load local hardcoded credentials if present. backend/.env is ignored by git.
if [ -f "$SCRIPT_DIR/backend/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    source "$SCRIPT_DIR/backend/.env"
    set +a
fi

# Require AWS creds from backend/.env or the caller's environment.
: "${AWS_ACCESS_KEY_ID:?Set AWS_ACCESS_KEY_ID before starting the proxy}"
: "${AWS_SECRET_ACCESS_KEY:?Set AWS_SECRET_ACCESS_KEY before starting the proxy}"
export AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-us-east-1}"

# Keep Oracle app DB vars out of LiteLLM proxy startup; otherwise LiteLLM enables Prisma DB mode.
unset DATABASE_URL
unset DATABASE_URL_SYNC

echo ""
echo "  ╔══════════════════════════════════════════╗"
echo "  ║   ORACLE Bedrock Proxy — localhost:$PORT  ║"
echo "  ╚══════════════════════════════════════════╝"
echo ""
echo "  Config : $CONFIG"
echo "  Region : $AWS_DEFAULT_REGION"
echo ""

# Check litellm is installed
if ! command -v litellm &>/dev/null; then
    echo "  LiteLLM not in PATH — trying venv..."
    LITELLM_BIN="$SCRIPT_DIR/backend/.venv/bin/litellm"
    if [ ! -f "$LITELLM_BIN" ]; then
        echo "  ❌ LiteLLM not found. Run: cd backend && uv pip install litellm boto3"
        exit 1
    fi
    LITELLM_CMD="$LITELLM_BIN"
else
    LITELLM_CMD="litellm"
fi

echo "  Starting proxy (Ctrl+C to stop)..."
echo ""

env -i \
    PATH="$PATH" \
    HOME="$HOME" \
    AWS_ACCESS_KEY_ID="$AWS_ACCESS_KEY_ID" \
    AWS_SECRET_ACCESS_KEY="$AWS_SECRET_ACCESS_KEY" \
    AWS_DEFAULT_REGION="$AWS_DEFAULT_REGION" \
    "$LITELLM_CMD" --config "$CONFIG" --port $PORT --host 0.0.0.0
