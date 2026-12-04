#!/usr/bin/env bash
# Master script. Run from anywhere with: bash run_all.sh [--fetch [--yes|--no-paid]]
# Cleans the data, reruns every analysis the paper reads, then builds paper/paper.pdf from paper/paper-latex.tex.
#   bash run_all.sh                 clean + analyze + build the paper from the inputs already in data/
#   bash run_all.sh --fetch         first download and score the inputs (build_inputs.sh), then the above;
#                                   any further option (--yes, --no-paid) is passed on to build_inputs.sh
# Needs the software in README.md ("Software setup"); without --fetch, also the inputs in data/ ("Inputs").
set -e  # Stop if a command fails.
cd "$(dirname "$0")"  # The project root.

# Python from `uv sync --locked` (.venv/), or python3 if the packages were installed another way.
PYTHON=python3
[ -x .venv/bin/python ] && PYTHON="$PWD/.venv/bin/python"  # Absolute: the analyses run from code/.

# 0. Optional: acquire the inputs (downloads, sampling, paid Pangram scoring; asks before spending credits).
if [ "${1:-}" = "--fetch" ]; then
  shift
  bash build_inputs.sh "$@"
fi

# 1. Data cleaning: rebuild the cleaned Reddit posts and panel from data/raw/, after checking the hand-coded inputs.
"$PYTHON" code/check_rule_dates.py      # Stops the run if the hand-coded rule dates have problems.
"$PYTHON" code/build_reddit_posts.py    # Cleaned post file and subreddit-by-month panel (data/derived/).
"$PYTHON" code/check_substack_pilot.py  # Checks the hand-coded Substack sheet.

# 2. Analysis: each script overwrites its CSVs and the paper's results in output/ (*.txt, *.tex, *.pdf).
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

# 3. Paper: build paper/paper.pdf (from the project root).
(cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error -jobname=paper paper-latex.tex)
echo "Built paper/paper.pdf"
