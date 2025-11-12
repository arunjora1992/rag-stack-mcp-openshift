#!/bin/bash
set -e

echo "[INIT] Starting OpenShift MCP HTTP proxy..."
nohup uvx mcpo --port 8001 -- uv run /app/k8s_mcp_server.py >/tmp/mcp.log 2>&1 &

sleep 3
#echo "[INIT] Launching Open WebUI..."
#exec python3 -m open_webui.main


echo "[INIT] Launching Open WebUI..."
exec /app/backend/start.sh

