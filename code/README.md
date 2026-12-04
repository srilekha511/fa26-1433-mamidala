# Code

Python scripts, run from the project root (or by `run_all.sh`, which runs the analyses from inside `code/`).
The main README gives the order. In short:

- **Acquire** (`build_inputs.sh` runs these): `fetch_*.py`, `build_ban_sample.py`, `sample_ban_text.py`,
  `select_controls.py`, `find_ai_flair_subreddits.py`, `fetch_rule_snapshots.py`, `extract_rule_snippets.py`,
  `score_pangram_api.py`, `score_substack_off.py`.
- **Clean** (`run_all.sh` runs these): `check_rule_dates.py`, `build_reddit_posts.py`, `check_substack_pilot.py`.
- **Analyze** (`run_all.sh`): `analyze_*.py`. Each writes its tables, figures and quoted numbers to `output/`
  through `paper_results.py`.
- **Shared helpers**: `arctic.py` (Arctic Shift API), `wayback.py`, `substack.py`, `substack_text.py`,
  `reddit_text.py`, `reddit_subreddits.py`, `paper_results.py`.
- **One-off, already run** (they write to committed hand-coded files; do not rerun): `substack_pilot.py`,
  `substack_deepen.py`, `list_mod_ai_posts.py`.
- **Not used in the paper**: `find_label_rule_subreddits.py`, `build_expansion_review.py`, `build_substack_frame.py`,
  `fetch_flair_counts.py`, `plot_wallpaper_flair.py`, `plot_study_flair_shares.py`, `score_pangram.py`.

Tests are in `tests/` (`python3 -m pytest tests`).
