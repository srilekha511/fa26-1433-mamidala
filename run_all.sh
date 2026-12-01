#!/usr/bin/env bash
# Master script. Run from anywhere with: bash run_all.sh
# Reruns every analysis the paper reads, then builds paper/paper.pdf from paper/paper-latex.tex.
# Needs the software in README.md ("Software setup") and the inputs in data/ ("Inputs"); it does not
# re-download or re-score anything.
set -e  # Stop if a command fails.
cd "$(dirname "$0")"  # The project root.

# Python from `uv sync --locked` (.venv/), or python3 if the packages were installed another way.
PYTHON=python3
[ -x .venv/bin/python ] && PYTHON="$PWD/.venv/bin/python"  # Absolute: the analyses run from code/.

# 1. Analysis: each script overwrites its CSVs and the paper's results in output/ (*.txt, *.tex, *.pdf).
(
  cd code
  "$PYTHON" analyze_ban_did.py       # Tables 4 and 8, Figure 1 (stacked event study of posts; about 1.5 minutes)
  "$PYTHON" analyze_ban_ai_share.py  # Tables 2, 3 and 9, Figure 2 (needs analyze_ban_did.py's output)
  "$PYTHON" analyze_ban_readers.py   # Tables 6 and 11
  "$PYTHON" analyze_reddit_did.py    # Appendix Table A1 and Figure A1
  # Substack (Section 5 and the Substack results)
  "$PYTHON" analyze_substack_sample.py    # detection-off shares and AI comparisons (CSVs the next two read)
  "$PYTHON" analyze_substack_readers.py   # engagement estimates
  "$PYTHON" analyze_substack_paper.py     # the four Substack tables and the numbers the text quotes
)

# 2. Paper: build paper/paper.pdf (from the project root).
(cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error -jobname=paper paper-latex.tex)
echo "Built paper/paper.pdf"
