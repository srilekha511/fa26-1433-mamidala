#!/usr/bin/env bash
# Rebuild every input the analyses read (README "Building the inputs", steps 1-4), in order.
#
# Run from anywhere:  bash build_inputs.sh            asks before the paid Pangram scoring
#                     bash build_inputs.sh --yes      scores without asking
#                     bash build_inputs.sh --no-paid  stops before the paid scoring
#
# Needs step 0 of the README first: the Python packages, Git LFS, and (for scoring) a Pangram API key in
# ~/.pangram_key. Every download skips what is already saved, so if the script stops, run it again.
#
# Skipped on purpose:
#   - Steps whose only use was the hand coding already committed in data/hand_coded/: the flair scan
#     (find_ai_flair_subreddits.py), the Wayback rule copies (fetch_rule_snapshots.py, extract_rule_snippets.py)
#     and the moderator-post list (list_mod_ai_posts.py). No later step reads their output.
#   - The Substack draws (substack_pilot.py, substack_deepen.py): they would overwrite the committed coded samples.
#   - The open Pangram model (score_pangram.py): the results use the API.
set -euo pipefail
cd "$(dirname "$0")"  # The project root.

PAID=ask
case "${1:-}" in
  --yes) PAID=yes ;;
  --no-paid) PAID=no ;;
  "") ;;
  *) echo "Unknown option: $1 (use --yes or --no-paid)"; exit 2 ;;
esac

step() { printf '\n==== %s\n' "$*"; }
PYTHON=python3  # Python from `uv sync --locked` (.venv/), or python3 if installed another way.
[ -x .venv/bin/python ] && PYTHON=.venv/bin/python
run() { echo "+ $PYTHON code/$*"; "$PYTHON" code/"$@"; }

# ---- Step 1: AIRules -----------------------------------------------------------------------------------------
step "Step 1: AIRules data"
AIRULES=data/raw/airules
mkdir -p "$AIRULES"
is_real() { [ -s "$1" ] && ! head -c 200 "$1" | grep -q 'git-lfs.github.com'; }  # Not missing or an LFS pointer.
if is_real "$AIRULES/longitudinal_subreddit_set.csv" && is_real "$AIRULES/rules_subreddit_set.csv"; then
  echo "Already in $AIRULES."
else
  command -v git-lfs >/dev/null || { echo "Git LFS is not installed; see README step 0."; exit 1; }
  CLONE=data/raw/AIRules-repo  # Inside data/raw/, so Git ignores it.
  [ -d "$CLONE/.git" ] || git clone https://github.com/sTechLab/AIRules "$CLONE"
  (cd "$CLONE" && git lfs pull)
  for f in longitudinal_subreddit_set.csv rules_subreddit_set.csv; do
    src=$(find "$CLONE" -name "$f" -not -path '*/.git/*' | head -1)
    [ -n "$src" ] || { echo "Could not find $f in $CLONE; copy it into $AIRULES by hand (README step 1)."; exit 1; }
    cp "$src" "$AIRULES/$f"
    is_real "$AIRULES/$f" || { echo "$f is a Git LFS pointer, not the data; run 'git lfs pull' in $CLONE."; exit 1; }
  done
  echo "Copied both files into $AIRULES."
fi

# ---- Step 2: AI-ban study, free part ---------------------------------------------------------------------------
step "Step 2: AI-ban sample and text sample"
run build_ban_sample.py
run sample_ban_text.py screen
run sample_ban_text.py sample

# ---- Step 3: labeling study ------------------------------------------------------------------------------------
step "Step 3: labeling study (largest download)"
run fetch_reddit_dumps.py posts
run fetch_reddit_dumps.py comments
run check_rule_dates.py  # Exits with an error, stopping the script, if the committed rule dates have problems.
run build_reddit_posts.py
run select_controls.py

# ---- Step 4: Substack, free part -------------------------------------------------------------------------------
step "Step 4: Substack sample, post text and engagement"
run analyze_substack_sample.py
run check_substack_pilot.py
run score_substack_off.py fetch
run score_substack_off.py fetch calib
run fetch_substack_engagement.py

# ---- Paid scoring (steps 2.4 and 4.3) --------------------------------------------------------------------------
step "Paid Pangram API scoring"
[ -f data/derived/ban_text_scoring_sample.parquet ] || run score_pangram_api.py select  # Choose posts once only.
echo "Reddit:";   run score_pangram_api.py project
echo "Substack:"; run score_substack_off.py project

if [ "$PAID" = ask ]; then
  if [ -t 0 ]; then
    read -r -p "Score the posts above with the Pangram API? This costs credits. [y/N] " answer
    [[ "$answer" =~ ^[Yy] ]] && PAID=yes || PAID=no
  else
    PAID=no  # No one to ask (e.g. run from another script); never spend credits silently.
  fi
fi
if [ "$PAID" != yes ]; then
  echo
  echo "Stopped before the paid scoring. To finish, run: bash build_inputs.sh --yes"
  echo "(Everything already done is saved and will be skipped.)"
  exit 0
fi
[ -s "$HOME/.pangram_key" ] || { echo "No API key in ~/.pangram_key; see README step 0."; exit 1; }

run score_pangram_api.py run 1000000  # Scores every chosen post not yet scored.
run score_pangram_api.py report
run score_substack_off.py run

# ---- After scoring ---------------------------------------------------------------------------------------------
step "Comments on scored posts, and Substack reader results"
run fetch_ban_comments.py
run analyze_substack_readers.py

step "Done. Next: bash run_all.sh"
