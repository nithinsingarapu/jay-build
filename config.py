"""
Configuration for the Product Review Agent.
Loads environment variables from .env. Supports layout:
  - backend/.env          (preferred when running from backend/review_agent)
  - backend/review_agent/.env
  - cwd/.env
"""

import os
from pathlib import Path

from dotenv import load_dotenv

_script_dir = Path(__file__).resolve().parent
_backend_dir = _script_dir.parent  # backend/ when this file is backend/review_agent/config.py

# Load .env: parent (backend/) first so backend/.env is used, then script dir, then cwd
_env_paths = [
    _backend_dir / ".env",
    _script_dir / ".env",
    Path.cwd() / ".env",
]
for _p in _env_paths:
    if _p.exists():
        load_dotenv(_p, override=True)
        break
else:
    load_dotenv()

# API — Groq (strip whitespace)
GROQ_API_KEY: str = (os.getenv("GROQ_API_KEY") or "").strip()
GROQ_MODEL: str = (os.getenv("GROQ_MODEL") or "llama-3.1-8b-instant").strip() or "llama-3.1-8b-instant"

# If key still missing, read from backend/.env or review_agent/.env (handles load_dotenv path edge cases)
if not GROQ_API_KEY:
    for _env_file in (_backend_dir / ".env", _script_dir / ".env"):
        if _env_file.exists():
            try:
                for line in _env_file.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line.startswith("GROQ_API_KEY="):
                        GROQ_API_KEY = line.split("=", 1)[1].strip().strip('"').strip("'")
                    elif line.startswith("GROQ_MODEL="):
                        GROQ_MODEL = line.split("=", 1)[1].strip().strip('"').strip("'") or GROQ_MODEL
            except Exception:
                pass
            if GROQ_API_KEY:
                break

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent
DEBUG_LOG = PROJECT_ROOT / "debug.log"

# HTTP
REQUEST_TIMEOUT_SECONDS = 8
USER_AGENT = "Mozilla/5.0 (compatible; BeautyAgent/1.0)"

# Search
PAGE_TRUNCATE_CHARS = 1500
SEARCH_DELAY_SECONDS = 1
MAX_RESULTS_PER_QUERY = 3

# Groq
GROQ_TEMPERATURE = 0.2
