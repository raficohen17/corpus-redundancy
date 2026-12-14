#!/usr/bin/env python3
"""Drop-in replacement for the 2011 script, runnable without installing.

USAGE: python lineBasedFingerPrint.py [directory] [MaxSimilarity:default-0.2] [FingerPrintLen:default-30]

The untouched Python 2 original is in legacy/lineBasedFingerPrint.py.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from corpus_redundancy.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
