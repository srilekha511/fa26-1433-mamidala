#!/usr/bin/env bash
# Run with: bash run_all.sh
# Reruns every analysis; each script overwrites its CSVs and results in output/ (*.txt, *.tex, *.pdf).
# Needs the derived data in data/derived/ (see README.md, "Inputs"); it does not re-download or re-score anything.
set -e  # Stop if a command fails.
cd "$(dirname "$0")/code"  # Run from the code/ folder next to this script.

python3 analyze_ban_did.py       # Tables 4 and 8, Figure 1 (stacked event study of posts; about 1.5 minutes)
python3 analyze_ban_ai_share.py  # Tables 2, 3 and 9, Figure 2 (needs analyze_ban_did.py's output)
python3 analyze_ban_readers.py   # Tables 6 and 11
python3 analyze_reddit_did.py    # Appendix Table A1 and Figure A1
