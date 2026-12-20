#!/bin/sh
# Legacy hosting entry point. Keep Streamlit security defaults enabled.
set -eu
exec streamlit run "$(dirname "$0")/rcm.py" --server.address=0.0.0.0 --server.port="${PORT:-8501}"
