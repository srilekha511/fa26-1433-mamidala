# Raw data

Source data as downloaded, before any cleaning. Git ignores this folder (except this README): the files are large,
and the Reddit and Substack text belongs to the people who wrote it. The main README (section 2, "Inputs") says how
to rebuild every folder; `bash build_inputs.sh` does it in one go. Dates below are when each folder was filled.

## AIRules (Lloyd et al., CHI 2025)

- `airules/longitudinal_subreddit_set.csv` and `airules/rules_subreddit_set.csv`: subreddit rules in July 2023 and
  November 2024, from https://github.com/sTechLab/AIRules (Git LFS). Copied 2026-10-27.

## Arctic Shift (Reddit posts and comments)

All from the Arctic Shift API, https://arctic-shift.photon-reddit.com (no account; requests need a User-Agent
header). Each script caches the API's replies here, so a stopped run restarts where it left off.

- `arctic/flair_sample/`: post flairs per study subreddit, `code/find_ai_flair_subreddits.py`, 2026-10-06 to 2026-10-27.
- `arctic/posts/`: every post and comment in the labeling-study subreddits, `code/fetch_reddit_dumps.py`,
  2026-10-18 to 2026-10-29.
- `arctic/ban_counts/`: monthly post counts for banned and comparison subreddits, `code/build_ban_sample.py`,
  2026-10-31 to 2026-11-01.
- `arctic/ban_text/`: text posts around each ban, `code/sample_ban_text.py`, 2026-11-03.
- `arctic/ban_comments/`: comments on every scored post, `code/fetch_ban_comments.py`, 2026-11-09 to 2026-11-12.
- `arctic/control_sample/`: comparison subreddits for the labeling study, `code/select_controls.py`, 2026-10-27.
- `arctic/expansion_review/`: the optional search for more study subreddits, `code/build_expansion_review.py`,
  2026-10-28. No result uses it.
- `flair_counts.csv`: an early exploration, `code/fetch_flair_counts.py`. No result uses it.

Capture timing changes in mid-2023: earlier posts were archived weeks or months after posting (after most
removals and flair edits); from about July 2023 posts were captured within seconds and usually re-captured about a
day later (`_meta.retrieved_2nd_on`). Posts with `_meta.note == "no_2nd_retrieval"` were never re-captured, so flair
added later is missing. `build_reddit_posts.py` records this as the `regime` column.

## Wayback Machine (subreddit rules)

- `wayback/`: monthly captures of each study subreddit's old.reddit sidebar, wiki rules page and
  about/rules page, via `code/fetch_rule_snapshots.py` and the CDX API
  (https://web.archive.org/cdx/search/cdx). `wayback/index.csv` gives each capture's URL.
  Captured 2026-10-18 to 2026-10-31.

## Pangram API (AI-text scores, model pangram-4.1; paid)

- `pangram/`: job list and raw results for the Reddit text sample, `code/score_pangram_api.py`, 2026-11-09.
- `pangram_substack/`: the same for the Substack posts, `code/score_substack_off.py`, 2026-12-01.

## Substack

- `substack_comments/`: one JSON file of public comments per sampled post, `code/fetch_substack_engagement.py`.
  The Substack post text and engagement counts are saved in `data/derived/`.
