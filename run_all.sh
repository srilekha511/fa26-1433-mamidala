#!/usr/bin/env bash
# Run with: bash run_all.sh
# Reruns every analysis the paper reads, then builds paper/paper.pdf from paper/paper-latex.tex.
# Needs the derived data in data/derived/ (see README.md, "Inputs"); it does not re-download or re-score anything.
set -e  # Stop if a command fails.
cd "$(dirname "$0")"  # Run from the folder containing this script.

# 1. Analysis: each script overwrites its CSVs and the paper's results in output/ (*.txt, *.tex, *.pdf).
cd code
python3 analyze_ban_did.py       # Tables 4 and 8, Figure 1 (stacked event study of posts; about 1.5 minutes)
python3 analyze_ban_ai_share.py  # Tables 2, 3 and 9, Figure 2 (needs analyze_ban_did.py's output)
python3 analyze_ban_readers.py   # Tables 6 and 11
python3 analyze_reddit_did.py    # Appendix Table A1 and Figure A1
cd ..

# 2. Build paper/paper.pdf.
cd paper
latexmk -pdf -interaction=nonstopmode -halt-on-error -jobname=paper paper-latex.tex

# 3. Package paper/overleaf-upload.zip: the source, the bibliography and every output file the build read
#    (listed in paper.fls), laid out so paper-latex.tex finds them in output/.
rm -rf overleaf && mkdir -p overleaf/output
grep '^INPUT \.\./output/' paper.fls | sed 's|^INPUT \.\./output/||' | sort -u | while read -r f; do
  cp "../output/$f" overleaf/output/
done
cp paper-latex.tex references.bib overleaf/
rm -f overleaf-upload.zip && (cd overleaf && zip -qr ../overleaf-upload.zip .) && rm -rf overleaf
