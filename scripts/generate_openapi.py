"""
Generate OpenAPI JSON for the FastAPI app without starting the server.
This script sets temporary environment variables for database and secret key,
imports the FastAPI app, calls app.openapi(), and writes the output to openapi.generated.json.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict


def ensure_env() -> None:
    """Ensure minimal required environment variables are set for import-time config."""
    os.environ.setdefault("SQL_DATABASE_URL", "sqlite:///./openapi.db")
    os.environ.setdefault("SECRET_KEY", "devsecret")
    os.environ.setdefault("API_PREFIX", "")


def main() -> None:
    """Generate and write OpenAPI schema to a JSON file in the project root."""
    ensure_env()
    from app.main import app  # Import after env is set
    schema: Dict[str, Any] = app.openapi()
    out_path: str = os.path.join(os.getcwd(), "openapi.generated.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, ensure_ascii=False, indent=2)
    print(f"OpenAPI generated: {out_path}; title={app.title}; paths={len(schema.get('paths', {}))}")


if __name__ == "__main__":
    main()
