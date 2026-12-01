"""Pull the comments on every scored post in the AI-ban text sample, for the reader-side outcomes.

Usage: python3 code/fetch_ban_comments.py   (after score_pangram_api.py)
Saves one file per post in data/raw/arctic/ban_comments/ (id, author, time, body, score, parent and capture times), so
a stopped run can be restarted. Posts the archive records with no comments are skipped. Pages newest-first, like
arctic.iter_window, because a few posts have more than one page of comments.
"""

import json

import pandas as pd

import arctic
from reddit_subreddits import ROOT
from score_pangram_api import CHOSEN, SCORES

CACHE = ROOT / "data" / "raw" / "arctic" / "ban_comments"
FIELDS = ["id", "author", "created_utc", "body", "score", "parent_id", "retrieved_on"]


def post_comments(post_id, get=arctic.get):
    """Every archived comment on one post."""
    seen, out, before = set(), [], None
    while True:
        params = {"link_id": post_id, "limit": arctic.PAGE, "sort": "desc"}
        if before is not None:
            params["before"] = before
        page = get("comments/search", params)
        new = [c for c in page if c["id"] not in seen]
        for c in new:
            seen.add(c["id"])
            out.append({**{f: c.get(f) for f in FIELDS},
                        "retrieved_2nd_on": (c.get("_meta") or {}).get("retrieved_2nd_on")})
        if len(page) < arctic.PAGE or not new:
            return out
        before = int(page[-1]["created_utc"]) + 1 if before is None or int(page[-1]["created_utc"]) + 1 < before \
            else int(page[-1]["created_utc"])


def main():
    chosen = pd.read_parquet(CHOSEN, columns=["id", "num_comments", "rank"])
    scored = set(pd.read_csv(SCORES)["id"])
    todo = chosen[chosen["id"].isin(scored) & (chosen["num_comments"] > 0)].sort_values("rank")
    CACHE.mkdir(parents=True, exist_ok=True)
    failed = []
    for i, post_id in enumerate(todo["id"], 1):
        path = CACHE / f"{post_id}.json"
        if not path.exists():
            try:
                path.write_text(json.dumps(post_comments(post_id)))
            except RuntimeError as e:  # archive outage: skip; a rerun picks the post up
                failed.append(post_id)
                print(f"  skipped {post_id}: {e}", flush=True)
        if i % 200 == 0 or i == len(todo):
            print(f"[{i}/{len(todo)}] skipped so far: {len(failed)}", flush=True)
    if failed:
        print(f"{len(failed)} posts skipped; run again to retry them")


if __name__ == "__main__":
    main()
