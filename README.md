# Research project title

Replace this text with a one-sentence description of the research question.

## Reproducing the project

### Software setup

- Python 3.13.1. From the project root: `python3 -m pip install -r requirements.txt` (versions tested are pinned
  there). Run tests with `python3 -m pytest tests`.

### Inputs

The paper's analyses read `data/derived/` (ban samples, monthly post counts, the scored text sample and its Pangram
scores), `data/hand_coded/` (committed) and the cached Arctic Shift posts and comments in `data/raw/arctic/`.
`data/raw/` and `data/derived/` are not in Git; the steps below rebuild them from the AIRules release, the Arctic
Shift API (pulled October-November 2026) and the Pangram API (pangram-4.1; paid, needs an API key). See
`data/raw/README.md` for each source. The Substack results (Section 5 and Tables 6, 7, 10 and 12 of the paper) come
from the Substack sample described below.

### Building the inputs

A fresh clone has none of the data the analyses read: `data/raw/` and `data/derived/` are not in Git. Follow the
steps below in order to rebuild them. Run every command from the project root (the folder that holds this README).

Two things to know before you start:

- **The hand coding is already done.** The files in `data/hand_coded/` (approved AI flairs, rule dates, the coded
  Substack samples and call-out codes) are committed. Steps marked *by hand* say where each file came from; you do
  not need to redo them to reproduce the results.
- **Stopped downloads can be restarted.** The fetch scripts save as they go and skip what is already saved, so if
  one stops, run the same command again.

**Shortcut:** after step 0, `bash build_inputs.sh` runs steps 1 to 4 in order. Before the paid Pangram scoring, it
shows how many posts and words are left and asks before spending credits (`--yes` skips the question, `--no-paid`
stops there). It skips the steps that only fed the committed hand coding (3.1, 3.2, 3.3 and 3.5) and never reruns
the Substack draws. If it stops, run it again: finished downloads and scores are skipped. The steps below are what it
runs, for doing them one at a time.

#### Step 0: Set up

1. Install Python 3.13.1, then the packages: `python3 -m pip install -r requirements.txt`.
2. Check the install: `python3 -m pytest tests`.
3. Install [Git LFS](https://git-lfs.com) and run `git lfs install` once. Step 1 needs it.
4. Get a [Pangram](https://www.pangram.com) API key and save it, on its own, in a file named `.pangram_key` in your
   home folder (`~/.pangram_key`). The scripts read it from there and never print it. The API is **paid**; steps 2.4
   and 4.3 use it.

The other sources (the Arctic Shift Reddit archive, the Wayback Machine and Substack's public pages) need no account.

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

To rebuild the Substack results from the coded files:

1. `python3 code/analyze_substack_sample.py`: how often authors turn AI detection off, and who does.
2. `python3 code/check_substack_pilot.py`: checks the pilot sheet and summarizes it.
3. Score the posts with detection off using the Pangram API (**paid**):
   1. `python3 code/score_substack_off.py fetch` downloads the text of the posts with detection off.
   2. `python3 code/score_substack_off.py fetch calib` downloads the posts used to compare the API with the
      reader scan.
   3. `python3 code/score_substack_off.py project` shows the posts and words to score, before paying.
   4. `python3 code/score_substack_off.py run` scores every downloaded post not yet scored.
4. `python3 code/fetch_substack_engagement.py`: downloads likes, comment counts, restacks and comments.
5. `python3 code/analyze_substack_readers.py`: the reader-side Substack results.

`run_all.sh` does not run the Substack scripts, so step 4 is the only way to rebuild them.
`code/build_substack_frame.py` builds a larger Substack sample. It has not been run yet, and no result uses it.

#### Optional: search for more study subreddits

Not needed to reproduce the results. `python3 code/find_label_rule_subreddits.py`, then
`python3 code/find_ai_flair_subreddits.py data/derived/airules_label_candidates.csv voluntary,switcher,ban`, then
`python3 code/build_expansion_review.py`, and read `data/derived/expansion_review.md`. Approved subreddits go into
`data/hand_coded/ai_flairs.csv` and through steps 3.2 to 3.7 like the original ones.

Earlier exploratory scripts, not used in the results: `code/fetch_flair_counts.py`, then
`code/plot_wallpaper_flair.py`.

### Run the analyses

With the inputs built (`bash build_inputs.sh`, or steps 0 to 3), from the project root: `bash run_all.sh`. It reruns the four Reddit analyses
(`analyze_ban_did.py`, `analyze_ban_ai_share.py`, `analyze_ban_readers.py`, `analyze_reddit_did.py`), which overwrite
every number (`output/*.txt`), table (`output/*.tex`) and figure (`output/*.pdf`) in `output/`.

## Repository structure

| Directory | Purpose |
|---|---|
| `code/` | Scripts used to acquire, clean, analyze, and visualize data |
| `data/raw/` | Original source data; ignored by Git unless explicitly allowed |
| `data/derived/` | Data created by the project's code; ignored by Git unless explicitly allowed |
| `output/` | Generated figures, tables, and other results |
| `docs/` | Project notes, including the Reddit analysis sample memo (`docs/analysis-sample-memo.md`) |

## Working practices

- Keep the `main` branch in a usable state.
- Use GitHub issues to record consequential tasks, questions, and decisions.
- Use short-lived branches to test important alternatives, then record the conclusion in the related issue.
- Commit small, coherent changes with descriptive messages.
- Never commit passwords, API keys, restricted data, or personally identifiable information.
- Update this README whenever the reproduction steps or directory structure change.
