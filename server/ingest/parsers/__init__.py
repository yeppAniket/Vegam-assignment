from __future__ import annotations
from pathlib import Path
from typing import Callable, List

from server.ingest.normalize import Segment

# Parser function signature: (file_path, doc_id, file_name) -> List[Segment]
ParserFn = Callable[[Path, str, str], List[Segment]]

_REGISTRY: dict[str, ParserFn] = {}


def register_parser(extension: str):
    """Decorator to register a parser for a file extension."""
    def decorator(fn: ParserFn) -> ParserFn:
        _REGISTRY[extension.lower().lstrip(".")] = fn
        return fn
    return decorator


def get_parser(file_type: str) -> ParserFn:
    """Return the parser function for the given file type/extension."""
    key = file_type.lower().lstrip(".")
    if key not in _REGISTRY:
        # Lazy import to populate registry
        _import_all()
        if key not in _REGISTRY:
            raise ValueError(f"No parser registered for file type: {file_type}")
    return _REGISTRY[key]


def _import_all():
    """Import all parser modules to trigger registration."""
    from server.ingest.parsers import (  # noqa: F401
        pdf_parser,
        docx_parser,
        pptx_parser,
        xlsx_parser,
        txt_parser,
    )
