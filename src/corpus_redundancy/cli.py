"""Command line interface, argument-compatible with the 2011 script."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from .fingerprint import (
    DEFAULT_FINGERPRINT_LEN,
    DEFAULT_MAX_SIMILARITY,
    SelectionResult,
    reduce_directory,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="corpus-redundancy",
        description=(
            "Select a subset of the files in a directory with an upper bound "
            "on the fingerprint similarity between any two kept files."
        ),
    )
    parser.add_argument("directory", type=Path, help="directory of text documents")
    parser.add_argument(
        "max_similarity",
        nargs="?",
        type=float,
        default=DEFAULT_MAX_SIMILARITY,
        help="maximum allowed similarity, 0-1 (default: %(default)s)",
    )
    parser.add_argument(
        "fingerprint_len",
        nargs="?",
        type=int,
        default=DEFAULT_FINGERPRINT_LEN,
        help="fingerprint length in characters; 20-40 work well (default: %(default)s)",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=Path("."),
        help="where to write the two output files (default: current directory)",
    )
    parser.add_argument(
        "--encoding", default="utf-8", help="input file encoding (default: %(default)s)"
    )
    parser.add_argument(
        "--keep-unfingerprinted",
        action="store_true",
        help="keep files too short to produce any fingerprint (the 2011 script dropped them)",
    )
    return parser


def output_paths(output_dir: Path, max_similarity: float, fingerprint_len: int):
    """Output file names, as produced by the original script."""
    suffix = f"{max_similarity}-{fingerprint_len}"
    return (
        output_dir / f"document-pairs-{suffix}",
        output_dir / f"corpusSubset-{suffix}",
    )


def format_pairs(result: SelectionResult) -> List[str]:
    """One ``rejected<TAB>kept<TAB>similarity`` line per rejected document."""
    return [f"{p.rejected}\t{p.kept}\t{p.similarity}\n" for p in result.rejected]


def write_outputs(
    result: SelectionResult, output_dir: Path, max_similarity: float, fingerprint_len: int
):
    output_dir.mkdir(parents=True, exist_ok=True)
    pairs_path, subset_path = output_paths(output_dir, max_similarity, fingerprint_len)
    pairs_path.write_text("".join(format_pairs(result)), encoding="utf-8")
    subset_path.write_text("".join(f"{name}\n" for name in result.kept), encoding="utf-8")
    return pairs_path, subset_path


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.directory.is_dir():
        parser.error(f"not a directory: {args.directory}")
    print(
        f"running on dir: {args.directory} maximum similarity: {args.max_similarity} "
        f"Length of fingerprint: {args.fingerprint_len}"
    )
    try:
        result = reduce_directory(
            args.directory,
            args.max_similarity,
            args.fingerprint_len,
            args.encoding,
            args.keep_unfingerprinted,
        )
    except ValueError as exc:
        parser.error(str(exc))
    pairs_path, subset_path = write_outputs(
        result, args.output_dir, args.max_similarity, args.fingerprint_len
    )
    print(
        f"kept {len(result.kept)}, rejected {len(result.rejected)}, "
        f"skipped (no fingerprints) {len(result.skipped)}"
    )
    print(f"wrote {subset_path} and {pairs_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
