# Voluntary and Mandatory AI Disclosure: Creator Labeling and Audience Engagement on Reddit and Substack

When labeling is voluntary, how much AI content do creators leave unlabeled, and do AI rules (bans on Reddit, an
author-controlled AI detector on Substack) or readers' reactions change that?

## Reproducing the project

You need three things, in this order: the software (1), the inputs (2), and then one command that rebuilds every
result and the paper (3). Run every command from the project root (the folder that holds this README); the scripts
use paths relative to it, so the project works from any folder.

### 1. Software setup

Tested on macOS with:

- **Python 3.13.1**, with packages installed by [uv](https://docs.astral.sh/uv/) (tested with uv 0.11).
  `pyproject.toml` lists the packages and `uv.lock` records the exact versions. From the project root:

  ```sh
  uv sync --locked                # installs Python 3.13 packages into .venv/; errors if pyproject.toml and uv.lock disagree
  source .venv/bin/activate       # so `python3` below is the project's Python (run_all.sh finds .venv/ on its own)
  python3 -m pytest tests         # check the install
  ```

  `code/score_pangram.py` (the open Pangram model, not used for the paper's scores) also needs
  `uv sync --locked --extra open-model`.
- **A TeX distribution with `latexmk`**, `pdflatex` and `bibtex`, to build the paper. Tested with TeX Live 2026
  (TinyTeX, pdfTeX 1.40.29) plus its `makecell` package. On macOS, MacTeX includes everything; on Debian or Ubuntu,
  install `latexmk texlive-latex-extra texlive-fonts-recommended`; on Windows with MiKTeX, install the `latexmk`
  package and Perl. Check with `latexmk --version`. uv does not install these.
- **Git LFS** ([git-lfs.com](https://git-lfs.com); run `git lfs install` once), to download the AIRules data.
- **A Pangram API key**, only to rescore posts (paid). Save the key, on its own, in `~/.pangram_key`; the scripts
  read it from there and never print it.

### 2. Inputs

`data/raw/` and `data/derived/` are not in Git, so a fresh clone has none of the data the analyses read. The
sources, and where each belongs:

| Source | Release or extract used | Where it goes | How to get it |
|---|---|---|---|
| AIRules (Lloyd et al., CHI 2025) | `longitudinal_subreddit_set.csv` and `rules_subreddit_set.csv` from github.com/sTechLab/AIRules (Git LFS) | `data/raw/airules/` | Step 1 below |
| Arctic Shift Reddit archive | Posts and comments pulled October-November 2026 | `data/raw/arctic/` | Steps 2 and 3 (no account needed) |
| Pangram API scores | Model pangram-4.1 | `data/derived/`, `data/raw/pangram*/` | Steps 2.4 and 4.2 (paid; needs an API key) |
| Substack public pages | Post text, engagement and comments for the coded sample, fetched November 13, 2026 | `data/derived/`, `data/raw/substack_comments/` | Step 4 (no account needed) |
| Hand coding | Approved AI flairs, rule dates, the coded Substack samples, call-out codes | `data/hand_coded/` | Already committed |

`data/raw/README.md` documents each source and its access dates. The paid Pangram API is the only input that needs
an account: anyone with a key can rerun steps 2.4 and 4.2. Every random draw uses a seed fixed in the code (for
example `SEED = 1433` in the Substack scripts, and seeds from each subreddit and window in `sample_ban_text.py`), so
the samples come out the same on every run.

Two things to know before you start:

- **The hand coding is already done.** Steps marked *by hand* say where each committed file came from; you do not
  need to redo them.
- **Stopped downloads can be restarted.** The fetch scripts save as they go and skip what is already saved, so if
  one stops, run the same command again.

**Shortcut:** `bash build_inputs.sh` (or `bash run_all.sh --fetch`, which then also builds everything) runs steps 1 to 4 in order. Before the paid Pangram scoring, it shows how many
posts and words are left and asks before spending credits (`--yes` skips the question, `--no-paid` stops there). It
skips the steps that only fed the committed hand coding (3.1, 3.2, 3.3 and 3.5) and never reruns the Substack draws.
If it stops, run it again: finished downloads and scores are skipped. The steps below are what it runs, for doing
them one at a time.

#### Step 1: Download the AIRules data

AIRules (Lloyd et al., CHI 2025) lists subreddits' rules in July 2023 and November 2024. Every Reddit step uses it.

1. Clone it outside this project: `git clone https://github.com/sTechLab/AIRules`.
2. Copy `longitudinal_subreddit_set.csv` and `rules_subreddit_set.csv` from that clone into `data/raw/airules/`
   in this project.
3. Check: `ls data/raw/airules` lists both files. If a file is only a few lines of text, Git LFS was not installed
   when you cloned; install it, then run `git lfs pull` inside the AIRules clone.

#### Step 2: AI-ban study (the main Reddit results)

1. `python3 code/build_ban_sample.py`: finds the subreddits that banned AI content, dates each ban, picks comparison
   subreddits and counts their posts per month.
2. `python3 code/sample_ban_text.py screen`: finds which of those subreddits post mostly text.
3. `python3 code/sample_ban_text.py sample`: draws a fixed random sample of text posts before and after each ban.
4. Score the sample with the Pangram API (**paid**):
   1. `python3 code/score_pangram_api.py select` chooses the posts to score.
   2. `python3 code/score_pangram_api.py project` shows how many posts and words are left, so you can estimate the
      cost before paying.
   3. `python3 code/score_pangram_api.py run N` scores the next N posts. Repeat until none are left.
   4. `python3 code/score_pangram_api.py report` shows the share flagged as AI so far.

   A free alternative is the open Pangram model, `python3 code/score_pangram.py` (accept the model's terms on
   Hugging Face first). The paper's numbers use the API.
5. `python3 code/fetch_ban_comments.py`: downloads the comments on every scored post, for the reader-side results.

#### Step 3: Labeling study (the Reddit appendix)

1. `python3 code/find_ai_flair_subreddits.py`: lists each study subreddit's post flairs. (*By hand*: the AI flairs
   were approved into `data/hand_coded/ai_flairs.csv`.)
2. `python3 code/fetch_rule_snapshots.py`: downloads monthly Wayback Machine copies of each subreddit's rules.
3. `python3 code/extract_rule_snippets.py`: pulls the AI-related rule lines out of those copies.
4. Download every post and comment in the study subreddits. This is the largest download.
   1. `python3 code/fetch_reddit_dumps.py size` counts them first.
   2. `python3 code/fetch_reddit_dumps.py posts`
   3. `python3 code/fetch_reddit_dumps.py comments`
5. `python3 code/list_mod_ai_posts.py`: lists moderator posts that mention AI. (*By hand*: these were used to date
   each subreddit's rule in `data/hand_coded/reddit_rule_dates.csv`.)
6. `python3 code/check_rule_dates.py`: checks the rule dates. It must print no problems before you go on.
7. `python3 code/build_reddit_posts.py`: builds the cleaned post file and the subreddit-by-month panel.
8. `python3 code/select_controls.py`: picks comparison subreddits and counts their posts per month.

#### Step 4: Substack study

The Substack sample was drawn and hand coded once, and the coded files are committed. The draws were made with
`code/substack_pilot.py` (pilot), `code/substack_pilot.py 11 data/hand_coded/substack_sample.csv` (full sample) and
`code/substack_deepen.py` (one more post per window). **Do not rerun these**: they write to the committed files.
(*By hand*: each post was opened while logged in to Substack, "Scan for AI text" was run, and the result was
recorded; see `code/substack_pilot.py` for the columns.)

To rebuild the Substack inputs from the coded files:

1. `python3 code/check_substack_pilot.py`: checks the pilot sheet and summarizes it.
2. Score the posts with detection off using the Pangram API (**paid**):
   1. `python3 code/score_substack_off.py fetch` downloads the text of the posts with detection off.
   2. `python3 code/score_substack_off.py fetch calib` downloads the posts used to compare the API with the
      reader scan.
   3. `python3 code/score_substack_off.py project` shows the posts and words to score, before paying.
   4. `python3 code/score_substack_off.py run` scores every downloaded post not yet scored.
3. `python3 code/fetch_substack_engagement.py`: downloads likes, comment counts, restacks and comments.

The Substack analyses themselves run in `run_all.sh` (below), like the Reddit ones.
`code/build_substack_frame.py` builds a larger Substack sample. It has not been run yet, and no result uses it.

#### Optional: search for more study subreddits

Not needed to reproduce the results. `python3 code/find_label_rule_subreddits.py`, then
`python3 code/find_ai_flair_subreddits.py data/derived/airules_label_candidates.csv voluntary,switcher,ban`, then
`python3 code/build_expansion_review.py`, and read `data/derived/expansion_review.md`. Approved subreddits go into
`data/hand_coded/ai_flairs.csv` and through steps 3.2 to 3.7 like the original ones.

Earlier exploratory scripts, not used in the results: `code/fetch_flair_counts.py`, then
`code/plot_wallpaper_flair.py`.

### 3. Build command

With the software and inputs in place, from the project root:

```sh
bash run_all.sh
```

This one script cleans the data, reruns every analysis and builds the paper:

1. **Cleaning**: `check_rule_dates.py` checks the hand-coded rule dates, `build_reddit_posts.py` rebuilds the cleaned
   Reddit posts and subreddit-by-month panel from `data/raw/`, and `check_substack_pilot.py` checks the coded
   Substack sheet.
2. **Analysis**: the four Reddit analyses (`analyze_ban_did.py`, `analyze_ban_ai_share.py`, `analyze_ban_readers.py`,
   `analyze_reddit_did.py`) and the three Substack ones (`analyze_substack_sample.py`, `analyze_substack_readers.py`,
   `analyze_substack_paper.py`). They overwrite every number (`output/*.txt`), table (`output/*.tex`) and figure
   (`output/*.pdf`) the paper reads; the paper has no hand-typed results.
3. **Paper**: builds **`paper/paper.pdf`** with latexmk.

To start from nothing (a fresh clone with no data), run `bash run_all.sh --fetch` instead: it first runs
`build_inputs.sh` (section 2), then the three stages above. `bash run_all.sh --fetch --yes` also pays for the
Pangram scoring without asking; `--fetch --no-paid` stops before it.

## Repository structure

| Directory | Purpose |
|---|---|
| `code/` | Scripts used to acquire, clean, analyze, and visualize data |
| `data/raw/` | Source data as downloaded (not in Git; its README lists each source and access date) |
| `data/derived/` | Cleaned and scored data built by the code (not in Git) |
| `data/hand_coded/` | Hand-coded inputs (in Git; its README documents each file) |
| `output/` | Generated figures, tables, and other results |
| `paper/` | The paper's LaTeX source (`paper-latex.tex`) and bibliography (`references.bib`); the build writes `paper.pdf` here |
| `tests/` | Unit tests (`python3 -m pytest tests`) |
| `docs/` | Project notes, including the Reddit analysis sample memo (`docs/analysis-sample-memo.md`) |
