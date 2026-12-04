#!/usr/bin/env bash
# 遥测脊 · 硬水位分叉（挤旧腾位 / 门口拒收）一键对拍复现脚本。
# 用法： bash verification/run_all.sh
# 产物： verification/artifacts/crosscheck_results.json（全量证据）
#        verification/artifacts/crosscheck_summary.md（检查表）
#        verification/artifacts/whitebox_rollback.json（事务回滚白盒证据）
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SERVER_PY="/workspace/.venv/bin/python"
if [ ! -x "$SERVER_PY" ] || ! "$SERVER_PY" -c "import fastapi, uvicorn" >/dev/null 2>&1; then
  echo "[run_all] 准备后端虚拟环境并安装依赖..."
  python3 -m venv /workspace/.venv
  /workspace/.venv/bin/pip install --quiet -r backend/requirements.txt
  SERVER_PY="/workspace/.venv/bin/python"
fi

echo "[run_all] 1/2 黑盒端到端对拍（自启 4 组隔离服务，含冷启动重启）..."
"$SERVER_PY" verification/harness/crosscheck.py

echo "[run_all] 2/2 白盒事务回滚与校验闸门..."
"$SERVER_PY" verification/harness/whitebox_rollback.py | tee verification/artifacts/whitebox_rollback.json

echo "[run_all] 完成。判定见 verification/artifacts/crosscheck_summary.md"
