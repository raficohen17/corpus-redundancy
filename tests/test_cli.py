import subprocess
import sys
from pathlib import Path

import pytest

from corpus_redundancy.cli import build_parser, format_pairs, main, output_paths
from corpus_redundancy.fingerprint import RedundantPair, SelectionResult

REPO = Path(__file__).resolve().parent.parent
LINE = "the quick brown fox jumps over the lazy dog again and again\n"


@pytest.fixture
def corpus(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "original").write_text(LINE + "a second, different line that is only in this file\n")
    (docs / "copy").write_text(LINE)
    return docs


def test_parser_defaults_match_original_script():
    args = build_parser().parse_args(["somedir"])
    assert (args.max_similarity, args.fingerprint_len) == (0.2, 30)


def test_parser_positional_arguments():
    args = build_parser().parse_args(["somedir", "0.5", "20"])
    assert (args.max_similarity, args.fingerprint_len) == (0.5, 20)


def test_output_paths_use_original_names(tmp_path):
    pairs, subset = output_paths(tmp_path, 0.5, 30)
    assert pairs.name == "document-pairs-0.5-30"
    assert subset.name == "corpusSubset-0.5-30"


def test_format_pairs():
    result = SelectionResult(rejected=[RedundantPair("b", "a", 0.75)])
    assert format_pairs(result) == ["b\ta\t0.75\n"]


def test_main_writes_subset_and_pairs(corpus, tmp_path, capsys):
    out = tmp_path / "out"
    assert main([str(corpus), "0.5", "10", "-o", str(out)]) == 0
    assert (out / "corpusSubset-0.5-10").read_text() == "original\n"
    assert (out / "document-pairs-0.5-10").read_text() == "copy\toriginal\t1.0\n"
    assert "kept 1, rejected 1" in capsys.readouterr().out


def test_main_rejects_missing_directory(tmp_path):
    with pytest.raises(SystemExit) as exc:
        main([str(tmp_path / "nope")])
    assert exc.value.code == 2


def test_main_rejects_bad_similarity(corpus, tmp_path):
    with pytest.raises(SystemExit) as exc:
        main([str(corpus), "7", "-o", str(tmp_path)])
    assert exc.value.code == 2


def test_root_script_runs_without_install(corpus, tmp_path):
    proc = subprocess.run(
        [sys.executable, str(REPO / "lineBasedFingerPrint.py"), str(corpus), "0.5", "10"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert (tmp_path / "corpusSubset-0.5-10").read_text() == "original\n"
