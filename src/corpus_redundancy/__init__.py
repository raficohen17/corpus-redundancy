"""Corpus redundancy manager: fingerprint-based near-duplicate removal (2011)."""

from .fingerprint import (
    DEFAULT_FINGERPRINT_LEN,
    DEFAULT_MAX_SIMILARITY,
    RedundantPair,
    SelectionResult,
    document_fingerprints,
    find_overlap,
    fingerprint_directory,
    line_fingerprints,
    processing_order,
    reduce_directory,
    select_subset,
)

__version__ = "1.0.0"

__all__ = [
    "DEFAULT_FINGERPRINT_LEN",
    "DEFAULT_MAX_SIMILARITY",
    "RedundantPair",
    "SelectionResult",
    "document_fingerprints",
    "find_overlap",
    "fingerprint_directory",
    "line_fingerprints",
    "processing_order",
    "reduce_directory",
    "select_subset",
]
