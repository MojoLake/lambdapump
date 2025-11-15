"""Utility script to export the FastAPI OpenAPI schema to disk."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from fastapi.openapi.utils import get_openapi

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import app


def export_schema(output_path: Path) -> None:
    """Render the current OpenAPI schema and persist it."""
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(schema, indent=2))


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Export the FastAPI OpenAPI schema to a JSON file."
    )
    default_output = (
        Path(__file__).resolve().parents[2] / "frontend" / "types" / "openapi.json"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=default_output,
        help="Destination path for the OpenAPI JSON file.",
    )
    return parser


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()
    export_schema(args.output)


if __name__ == "__main__":
    main()
