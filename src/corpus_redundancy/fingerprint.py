"""Line-based fingerprinting for corpus redundancy reduction.

Python 3 port of ``lineBasedFingerPrint.py`` (Raphael Cohen, Ben-Gurion
University, 2011). The algorithm is unchanged:

1. Every line of every document is cut into non-overlapping chunks of
   ``fingerprint_len`` characters (the remainder of the line is dropped).
   Each distinct chunk is a fingerprint.
2. Documents are visited from largest to smallest file size.
3. A document is rejected when the share of its distinct fingerprints that
   also occur in a single already-accepted document exceeds
   ``max_similarity``. Otherwise it is accepted into the subset.
"""

from __future__ import annotations

import os
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Set, Tuple

DEFAULT_MAX_SIMILARITY = 0.2
DEFAULT_FINGERPRINT_LEN = 30  # 20-40 are good lengths


@dataclass(frozen=True)
class RedundantPair:
    """A rejected document and the accepted document it overlaps with."""

    rejected: str
    kept: str
    similarity: float


@dataclass
class SelectionResult:
    """Outcome of a redundancy-reduction run."""

    kept: List[str] = field(default_factory=list)
    rejected: List[RedundantPair] = field(default_factory=list)
    skipped: List[str] = field(default_factory=list)  # no fingerprints at all


def line_fingerprints(line: str, fingerprint_len: int) -> List[str]:
    """Cut one line into non-overlapping chunks of ``fingerprint_len`` chars.

    A trailing partial chunk is discarded, so lines shorter than
    ``fingerprint_len`` yield nothing.
    """
    if fingerprint_len <= 0:
        raise ValueError("fingerprint_len must be positive")
    chunks = len(line) // fingerprint_len
    return [
        line[i * fingerprint_len : (i + 1) * fingerprint_len] for i in range(chunks)
    ]


def document_fingerprints(lines: Iterable[str], fingerprint_len: int) -> Set[str]:
    """Return the set of distinct fingerprints of a document."""
    prints: Set[str] = set()
    for line in lines:
        prints.update(line_fingerprints(line, fingerprint_len))
    return prints


def read_lines(path: Path, encoding: str = "utf-8") -> List[str]:
    """Read a file as lines, keeping line endings as the original script did.

    Undecodable bytes are replaced rather than raising: clinical and legacy
    corpora are rarely clean.
    """
    with open(path, "r", encoding=encoding, errors="replace", newline="") as fh:
        return fh.readlines()


def fingerprint_directory(
    directory: Path, fingerprint_len: int, encoding: str = "utf-8"
) -> Dict[str, Set[str]]:
    """Fingerprint every regular file directly inside ``directory``."""
    result: Dict[str, Set[str]] = {}
    for name in sorted(os.listdir(directory)):
        path = Path(directory) / name
        if path.is_file():
            result[name] = document_fingerprints(
                read_lines(path, encoding), fingerprint_len
            )
    return result


def processing_order(sizes: Mapping[str, int]) -> List[str]:
    """Order documents largest first; ties broken by name, descending.

    This matches the original ``sort(reverse=True)`` over ``[size, name]``.
    """
    return [name for _, name in sorted(((s, n) for n, s in sizes.items()), reverse=True)]


def find_overlap(
    prints: Set[str], index: Mapping[str, List[str]], max_similarity: float
) -> Optional[Tuple[str, float]]:
    """Find an accepted document sharing more than ``max_similarity`` of ``prints``.

    ``index`` maps a fingerprint to the accepted documents containing it.
    Returns ``(document, similarity)`` for the first offender, else ``None``.
    """
    shared: Dict[str, int] = defaultdict(int)
    for fp in prints:
        for doc in index.get(fp, ()):
            shared[doc] += 1
    threshold = len(prints) * max_similarity
    for doc, count in shared.items():
        if count > threshold:
            return doc, count / len(prints)
    return None


def select_subset(
    fingerprints: Mapping[str, Set[str]],
    sizes: Mapping[str, int],
    max_similarity: float = DEFAULT_MAX_SIMILARITY,
    keep_unfingerprinted: bool = False,
) -> SelectionResult:
    """Greedily pick a subset with bounded pairwise fingerprint similarity.

    Documents without any fingerprint (every line shorter than the
    fingerprint length) were silently dropped by the 2011 script. That is
    still the default; pass ``keep_unfingerprinted=True`` to keep them.
    """
    if not 0 <= max_similarity <= 1:
        raise ValueError("max_similarity must be between 0 and 1")
    result = SelectionResult()
    index: Dict[str, List[str]] = defaultdict(list)
    for name in processing_order({n: sizes[n] for n in fingerprints}):
        prints = fingerprints[name]
        if not prints:
            (result.kept if keep_unfingerprinted else result.skipped).append(name)
            continue
        overlap = find_overlap(prints, index, max_similarity)
        if overlap is not None:
            result.rejected.append(RedundantPair(name, overlap[0], overlap[1]))
            continue
        result.kept.append(name)
        for fp in prints:
            index[fp].append(name)
    return result


def reduce_directory(
    directory: Path,
    max_similarity: float = DEFAULT_MAX_SIMILARITY,
    fingerprint_len: int = DEFAULT_FINGERPRINT_LEN,
    encoding: str = "utf-8",
    keep_unfingerprinted: bool = False,
) -> SelectionResult:
    """Fingerprint a directory of documents and select a non-redundant subset."""
    directory = Path(directory)
    fingerprints = fingerprint_directory(directory, fingerprint_len, encoding)
    sizes = {name: (directory / name).stat().st_size for name in fingerprints}
    return select_subset(fingerprints, sizes, max_similarity, keep_unfingerprinted)
