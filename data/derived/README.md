# Derived data

Files the code builds from `data/raw/` and `data/hand_coded/`: the cleaned Reddit posts and subreddit-by-month panel
(`code/build_reddit_posts.py`), the ban sample and its comparison subreddits (`code/build_ban_sample.py`,
`code/select_controls.py`), the text samples and their Pangram scores (`code/sample_ban_text.py`,
`code/score_pangram_api.py`), and the Substack post text, scores and engagement (`code/score_substack_off.py`,
`code/fetch_substack_engagement.py`). Git ignores this folder (except this README). `bash run_all.sh --fetch`
rebuilds it; the main README lists each step.
