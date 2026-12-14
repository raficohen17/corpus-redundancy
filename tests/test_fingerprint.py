import pytest

from corpus_redundancy.fingerprint import (
    RedundantPair,
    document_fingerprints,
    find_overlap,
    fingerprint_directory,
    line_fingerprints,
    processing_order,
    read_lines,
    reduce_directory,
    select_subset,
)


def write(directory, name, text):
    (directory / name).write_text(text, encoding="utf-8")


class TestLineFingerprints:
    def test_cuts_non_overlapping_chunks(self):
        assert line_fingerprints("abcdefgh", 4) == ["abcd", "efgh"]

    def test_drops_trailing_partial_chunk(self):
        assert line_fingerprints("abcdefghij", 4) == ["abcd", "efgh"]

    def test_short_line_has_no_fingerprints(self):
        assert line_fingerprints("abc", 4) == []

    def test_newline_counts_as_a_character(self):
        assert line_fingerprints("abc\n", 4) == ["abc\n"]

    @pytest.mark.parametrize("bad", [0, -3])
    def test_rejects_non_positive_length(self, bad):
        with pytest.raises(ValueError):
            line_fingerprints("abcd", bad)


class TestDocumentFingerprints:
    def test_deduplicates_across_lines(self):
        assert document_fingerprints(["aaaa", "aaaabbbb"], 4) == {"aaaa", "bbbb"}

    def test_chunks_do_not_span_lines(self):
        assert document_fingerprints(["ab", "cd"], 4) == set()


class TestReadLines:
    def test_keeps_line_endings(self, tmp_path):
        (tmp_path / "f").write_bytes(b"one\r\ntwo\n")
        assert read_lines(tmp_path / "f") == ["one\r\n", "two\n"]

    def test_replaces_undecodable_bytes(self, tmp_path):
        (tmp_path / "f").write_bytes(b"caf\xe9\n")
        assert read_lines(tmp_path / "f") == ["caf�\n"]


class TestFingerprintDirectory:
    def test_fingerprints_files_and_ignores_subdirectories(self, tmp_path):
        write(tmp_path, "a.txt", "abcdefgh")
        (tmp_path / "sub").mkdir()
        assert fingerprint_directory(tmp_path, 4) == {"a.txt": {"abcd", "efgh"}}


class TestProcessingOrder:
    def test_largest_first(self):
        assert processing_order({"small": 1, "big": 9, "mid": 5}) == ["big", "mid", "small"]

    def test_ties_broken_by_name_descending(self):
        assert processing_order({"a": 3, "b": 3}) == ["b", "a"]


class TestFindOverlap:
    def test_none_when_index_empty(self):
        assert find_overlap({"x", "y"}, {}, 0.2) is None

    def test_reports_document_and_similarity(self):
        index = {"x": ["kept"], "y": ["kept"]}
        assert find_overlap({"x", "y", "z", "w"}, index, 0.25) == ("kept", 0.5)

    def test_exactly_at_threshold_is_not_redundant(self):
        assert find_overlap({"x", "y"}, {"x": ["kept"]}, 0.5) is None

    def test_overlap_is_per_document_not_pooled(self):
        index = {"x": ["k1"], "y": ["k2"]}
        assert find_overlap({"x", "y", "z", "w"}, index, 0.25) is None


class TestSelectSubset:
    def test_rejects_copy_of_larger_document(self):
        prints = {"big": {"a", "b", "c"}, "copy": {"a", "b"}, "other": {"q"}}
        sizes = {"big": 30, "copy": 20, "other": 10}
        result = select_subset(prints, sizes, 0.5)
        assert result.kept == ["big", "other"]
        assert result.rejected == [RedundantPair("copy", "big", 1.0)]

    def test_higher_threshold_keeps_partial_overlap(self):
        prints = {"big": {"a", "b", "c", "d"}, "part": {"a", "x", "y", "z"}}
        sizes = {"big": 2, "part": 1}
        assert select_subset(prints, sizes, 0.2).kept == ["big"]
        assert select_subset(prints, sizes, 0.3).kept == ["big", "part"]

    def test_rejected_document_does_not_block_later_ones(self):
        prints = {"a": {"1", "2"}, "b": {"1", "2", "9"}, "c": {"9"}}
        sizes = {"a": 3, "b": 2, "c": 1}
        result = select_subset(prints, sizes, 0.5)
        assert result.kept == ["a", "c"]

    def test_unfingerprinted_documents_are_skipped_by_default(self):
        result = select_subset({"tiny": set(), "ok": {"a"}}, {"tiny": 1, "ok": 2}, 0.2)
        assert result.kept == ["ok"]
        assert result.skipped == ["tiny"]

    def test_unfingerprinted_documents_can_be_kept(self):
        result = select_subset(
            {"tiny": set(), "ok": {"a"}}, {"tiny": 1, "ok": 2}, 0.2, keep_unfingerprinted=True
        )
        assert result.kept == ["ok", "tiny"]
        assert result.skipped == []

    @pytest.mark.parametrize("bad", [-0.1, 1.5])
    def test_rejects_out_of_range_similarity(self, bad):
        with pytest.raises(ValueError):
            select_subset({}, {}, bad)


class TestReduceDirectory:
    def test_end_to_end_copy_paste_note(self, tmp_path):
        shared = "Patient presents with chest pain radiating to the left arm.\n"
        write(tmp_path, "note1", shared + "Plan: admit for observation and serial troponins now.\n")
        write(tmp_path, "note2", shared)
        write(tmp_path, "note3", "Completely unrelated discharge summary text goes here.\n")
        result = reduce_directory(tmp_path, max_similarity=0.5, fingerprint_len=10)
        assert sorted(result.kept) == ["note1", "note3"]
        assert [(p.rejected, p.kept) for p in result.rejected] == [("note2", "note1")]
        assert result.rejected[0].similarity == 1.0
