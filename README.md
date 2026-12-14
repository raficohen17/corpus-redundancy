# Corpus redundancy manager

**An early text-deduplication effort, from 2011.**

> **Legacy project (2011), early dedup work.** This is research code I wrote in 2011 at the
> Computer Science Department of Ben-Gurion University, originally published
> on SourceForge as
> [corpusredundanc](https://sourceforge.net/projects/corpusredundanc/).
> It is preserved here and ported to modern Python 3 so it still runs. The
> algorithm is unchanged; it is not under active development.

Redundancy from copy-paste operations in text creates bias in machine learning
for NLP. This tool takes a directory of text documents and produces a subset of
those documents with an upper bound on the similarity between any two of them.

## Early dedup work

This is an early piece of corpus deduplication work: years before near-duplicate
removal became a routine step in preparing training corpora for language
models, it showed on clinical notes that copy-pasted text distorts what
text-mining models learn, and that a cheap fingerprinting pass fixes it.

At the time the work was rejected from top ML and NLP venues such as NeurIPS
and ACL. It was eventually published in *BMC Bioinformatics* in 2013.

## The paper

Cohen R, Elhadad M, Elhadad N.
**Redundancy in electronic health record corpora: analysis, impact on text
mining performance and mitigation strategies.**
*BMC Bioinformatics* 2013 Jan 16;14:10.
[doi:10.1186/1471-2105-14-10](https://doi.org/10.1186/1471-2105-14-10) ·
[PMC3599108](https://pmc.ncbi.nlm.nih.gov/articles/PMC3599108/) ·
PMID 23323800

### Abstract

**Background.** The increasing availability of Electronic Health Record (EHR)
data and specifically free-text patient notes presents opportunities for
phenotype extraction. Text-mining methods in particular can help disease
modeling by mapping named-entities mentions to terminologies and clustering
semantically related terms. EHR corpora, however, exhibit specific statistical
and linguistic characteristics when compared with corpora in the biomedical
literature domain. We focus on copy-and-paste redundancy: clinicians typically
copy and paste information from previous notes when documenting a current
patient encounter. Thus, within a longitudinal patient record, one expects to
observe heavy redundancy. In this paper, we ask three research questions:
(i) How can redundancy be quantified in large-scale text corpora?
(ii) Conventional wisdom is that larger corpora yield better results in text
mining. But how does the observed EHR redundancy affect text mining? Does such
redundancy introduce a bias that distorts learned models? Or does the
redundancy introduce benefits by highlighting stable and important subsets of
the corpus? (iii) How can one mitigate the impact of redundancy on text mining?

**Results.** We analyze a large-scale EHR corpus and quantify redundancy both
in terms of word and semantic concept repetition. We observe redundancy levels
of about 30% and non-standard distribution of both words and concepts. We
measure the impact of redundancy on two standard text-mining applications:
collocation identification and topic modeling. We compare the results of these
methods on synthetic data with controlled levels of redundancy and observe
significant performance variation. Finally, we compare two mitigation
strategies to avoid redundancy-induced bias: (i) a baseline strategy, keeping
only the last note for each patient in the corpus; (ii) removing redundant
notes with an efficient fingerprinting-based algorithm. For text mining,
preprocessing the EHR corpus with fingerprinting yields significantly better
results.

**Conclusions.** Before applying text-mining techniques, one must pay careful
attention to the structure of the analyzed corpora. While the importance of
data cleaning has been known for low-level text characteristics (e.g., encoding
and spelling), high-level and difficult-to-quantify corpus characteristics,
such as naturally occurring redundancy, can also hurt text mining.
Fingerprinting enables text-mining techniques to leverage available data in
the EHR corpus, while avoiding the bias introduced by redundancy.

### Citation

```bibtex
@article{cohen2013redundancy,
  title   = {Redundancy in electronic health record corpora: analysis, impact on text mining performance and mitigation strategies},
  author  = {Cohen, Raphael and Elhadad, Michael and Elhadad, No{\'e}mie},
  journal = {BMC Bioinformatics},
  volume  = {14},
  pages   = {10},
  year    = {2013},
  doi     = {10.1186/1471-2105-14-10}
}
```

## How it works

1. Every line of every document is cut into non-overlapping chunks of
   `FingerPrintLen` characters (default 30; 20-40 work well). Each distinct
   chunk is a fingerprint. Lines shorter than the fingerprint length
   contribute nothing.
2. Documents are visited from largest to smallest.
3. A document is rejected if more than `MaxSimilarity` (default 0.2) of its
   distinct fingerprints also appear in one single already-accepted document.
   Otherwise it joins the subset.

An inverted index from fingerprint to accepted documents keeps this close to
linear in corpus size, with no pairwise comparison.

## Usage

Requires Python 3.9+. No dependencies.

```bash
pip install git+https://github.com/raficohen17/corpus-redundancy.git
```

```bash
corpus-redundancy <directory> [MaxSimilarity] [FingerPrintLen]
```

The original invocation still works from a checkout, without installing:

```bash
python lineBasedFingerPrint.py trainRed5-8 0.5 30
```

Both write two files (to the current directory, or to `-o DIR`):

| File | Content |
| --- | --- |
| `corpusSubset-<sim>-<len>` | names of the kept, non-redundant documents, one per line |
| `document-pairs-<sim>-<len>` | `rejected<TAB>kept<TAB>similarity` for each removed document |

Options added in the port: `-o/--output-dir`, `--encoding` (default `utf-8`,
undecodable bytes are replaced), and `--keep-unfingerprinted` (see below).

As a library:

```python
from corpus_redundancy import reduce_directory

result = reduce_directory("notes/", max_similarity=0.2, fingerprint_len=30)
result.kept       # list of file names
result.rejected   # list of RedundantPair(rejected, kept, similarity)
```

## What changed from the 2011 script

The untouched Python 2.6 original and its readme are in [`legacy/`](legacy/).

- Python 3; packaged (`pyproject.toml`), split into small tested functions,
  `pytest` suite.
- Proper argument parsing and validation; the original crashed with no
  arguments and silently fell back to defaults on unparsable ones.
- Fingerprints are cut over decoded characters instead of raw bytes, so
  results can differ from the original on non-ASCII text.
- `corpusSubset-*` is written in selection order (largest document first)
  instead of arbitrary dict order. The set of documents is the same.
- Subdirectories inside the input directory are ignored instead of crashing.

Kept on purpose, because it is what the paper's experiments ran: documents in
which every line is shorter than the fingerprint length produce no fingerprints
and are left out of the subset. Pass `--keep-unfingerprinted` to keep them.

The port was checked with unit tests, not by re-running the Python 2 original
side by side on the experiment corpora.

## Experiment data

The synthetic corpora and outputs from the paper's experiments are too large
for this repository and remain on SourceForge:

- [`collocations.zip`](https://sourceforge.net/projects/corpusredundanc/files/collocations.zip/download):
  collocation identification experiments with Text-NSP.
- [`lda.zip`](https://sourceforge.net/projects/corpusredundanc/files/lda.zip/download):
  topic model experiments with Mallet (about 230 MB).

## Development

```bash
pip install -e ".[test]"
```

```bash
pytest
```
