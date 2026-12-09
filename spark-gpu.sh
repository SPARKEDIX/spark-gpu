#!/usr/bin/env sh
# Spark GPU zero-setup MCP launcher (Linux/macOS)
PYTHON="${PYTHON:-python3}"
exec "$PYTHON" "$(dirname "$0")/spark_gpu_mcp.py" "$@"
