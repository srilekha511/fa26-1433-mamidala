"""Reader side of the AI-ban text sample: do readers engage less with posts Pangram flags as AI, do they call them
out, and does a ban change either.

Usage: python3 code/analyze_ban_readers.py   (after fetch_ban_comments.py)
       python3 code/analyze_ban_readers.py callouts   write 60 random call-out matches for a precision check
Writes output/ban_readers_summary.csv (each outcome for flagged and other posts, by group and window) and
output/ban_readers_estimates.csv; for the paper, Table 6 (output/reddit-summary.tex), Table 11 (output/readers.tex)
and the numbers its text quotes (output/readers-*.txt).

Outcomes, per scored post:
  score       the post's score 1-3 days after posting. From mid-2023 Arctic Shift captures posts within seconds, when
              the score is still about 1, and re-captures most of them 1.5 days later (none in March 2024; some
              mid-2023 posts only about two years later). Only scores recorded at 1-3 days are used, so every score
              is measured at about the same age. A check uses any snapshot at least a day old; the fixed effects
              compare posts within a subreddit and window, where capture ages are similar.
  comments    comments within COMMENT_DAYS of the post, not counting the post's author or AutoModerator. Counted
              from the pulled comments rather than the post's num_comments, which is frozen at capture.
  callout     1 if any of those comments says the post is AI-written (CALLOUT). Pre-ChatGPT posts give the rate at
              which human posts are called out.

Estimates, by least squares with standard errors clustered by subreddit:
  AI penalty    outcome on flagged, with stack-by-subreddit-by-window fixed effects, so flagged posts are compared with
                other posts in the same subreddit and window. Descriptive: readers may respond to the AI or to whatever
                else differs about AI posts.
  ban change    adds flagged x post, flagged x treated and flagged x treated x post; the last is the change in the AI
                penalty at a ban. Few posts are flagged (232 in the pre and post windows), so this has little power.
"""

import json
import re
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

import paper_results as pr
from analyze_ban_ai_share import dummies, load
from fetch_ban_comments import CACHE as COMMENTS
from reddit_subreddits import ROOT
from sample_ban_text import CACHE as POSTS

OUTPUT = ROOT / "output"
CODES = ROOT / "data" / "hand_coded" / "callout_codes.csv"  # see callout_sample
COMMENT_DAYS = 7
SCORE_AGE = (1, 3)  # days; the archive's re-capture is at about 1.5 days
AI = r"(ai|a\.i\.|chat ?gpt|gpt|an? llm|llms?|a bot|a chatbot|chatbots?)"
# A call-out must point at the post or its author. The first pattern (2026-11-09) also matched generic talk about AI,
# mostly in threads debating the AI rule; a hand check of 60 matches found about 30% were call-outs. Tightened
# 2026-11-13 using that check (tests/test_analyze_ban_readers.py holds the examples).
CALLOUT = re.compile(
    # you used ChatGPT / did you use AI to write this / OP used an LLM
    rf"\b(you|u|op)\b[^.\n?]{{0,12}}\b(use|used|using)\s+(an? )?{AI}\b"
    # it / this / something was written by AI; feels like it was generated with ChatGPT
    rf"|\b(it|this|that|something|someone)\b[^.\n?]{{0,15}}\b(written|generated|produced|wrote|made)\s+(by|with|using)\b"
    rf"[^.\n]{{0,10}}\b{AI}\b"
    # is this AI / this is an AI / that's because it is AI / this is literally ChatGPT produced
    rf"|\b(is this|was this|is that|this is|this was|it is|it's|its)\s+(literally |clearly |obviously |definitely |just |"
    rf"so |totally )?(an? )?{AI}(?!\s+(art|image|images|tool|tools|model|models|assistant|generators?|is|are|can|"
    rf"will|should|content))\b"
    # reads like some ChatGPT blurb / sounds like AI
    rf"|\b(reads|sounds|looks|feels|seems)\s+(like|as if)\s+(an? |some )?{AI}\b"
    # AI slop
    rf"|\b{AI}[- ](slop|garbage|drivel|nonsense)\b",
    re.IGNORECASE)
# A short comment that just says "AI generated" or "obviously AI" is about the post.
SHORT_CALLOUT = re.compile(rf"\b{AI}[- ](generated|written)\b|\b(obviously|clearly|definitely)\s+{AI}\b", re.IGNORECASE)
SHORT = 60  # characters
SKIP_AUTHORS = {"AutoModerator", "[deleted]"}


def is_callout(text):
    if not text:
        return False
    return CALLOUT.search(text) is not None or (len(text) <= SHORT and SHORT_CALLOUT.search(text) is not None)


def load_codes():
    """Hand codes for every comment the pattern matches: {comment id: 1 if it says the post is AI-written}."""
    if not CODES.exists():
        return {}
    c = pd.read_csv(CODES, dtype={"comment_id": str})
    return dict(zip(c["comment_id"], c["callout"].astype(int)))


def coded_callout(comment, codes):
    """A pattern match that the hand codes confirm. A match not yet coded counts by the pattern alone."""
    return is_callout(comment.get("body")) and bool(codes.get(comment["id"], 1))


def capture_info(df):
    """Each post's score and the age in days at which it was recorded: the re-capture if there is one, otherwise the
    single capture. score_age is NaN if neither time is recorded."""
    rows = []
    for (sub, day), _ in df.groupby(["subreddit", "day"]):
        for p in json.loads((POSTS / sub / f"{day}.json").read_text()):
            meta = p.get("_meta") or {}
            last = meta.get("retrieved_2nd_on") or p.get("retrieved_on") or meta.get("retrieved_on")
            rows.append({"id": p["id"], "score_snapshot": p.get("score"),
                         "score_age": (last - p["created_utc"]) / 86400 if last else np.nan})
    return pd.DataFrame(rows).drop_duplicates("id")


def comment_outcomes(df):
    """Comments within COMMENT_DAYS by others than the post's author and AutoModerator, and whether any calls the post
    AI. Posts the archive records with no comments get zero. Posts with comments that have not been pulled yet get NaN,
    so a partial pull is a subsample (the pull goes in random rank order) rather than a run of false zeros."""
    rows, codes = [], load_codes()
    for post_id, author, created, n in df[["id", "author", "created_utc", "num_comments"]].itertuples(index=False):
        path = COMMENTS / f"{post_id}.json"
        if not path.exists() and n > 0:
            rows.append({"id": post_id, "fetched": False, "comments": np.nan, "callout": np.nan})
            continue
        comments = json.loads(path.read_text()) if path.exists() else []
        keep = [c for c in comments if c.get("author") not in SKIP_AUTHORS | {author}
                and int(c["created_utc"]) - created < COMMENT_DAYS * 86400]
        rows.append({"id": post_id, "fetched": path.exists(), "comments": len(keep),
                     "callout": float(any(coded_callout(c, codes) for c in keep))})
    return pd.DataFrame(rows)


def build():
    df, _ = load()
    df = df.merge(capture_info(df), on="id", how="left").merge(comment_outcomes(df), on="id", how="left")
    score = np.log1p(df["score_snapshot"].clip(lower=0))
    df["recaptured"] = df["score_age"].between(*SCORE_AGE)
    df["log_score"] = score.where(df["recaptured"])
    df["log_score_any_age"] = score.where(df["score_age"] >= 1)
    df["log_comments"] = np.log1p(df["comments"])
    return df


def ols_fe(d, y, regressors, fe):
    """y on regressors with fixed effects for each value of fe; SEs clustered by subreddit. {name: (coef, se, p)}."""
    d = d.dropna(subset=[y])
    x = np.column_stack([d[r].to_numpy(float) for r in regressors] + [dummies(fe.loc[d.index])])
    yv = d[y].to_numpy(float)
    bread = np.linalg.pinv(x.T @ x)
    b = bread @ x.T @ yv
    groups = pd.factorize(d["subreddit"])[0]
    scores = np.zeros((groups.max() + 1, x.shape[1]))
    np.add.at(scores, groups, x * (yv - x @ b)[:, None])
    g = len(scores)
    se = np.sqrt(np.diag(bread @ scores.T @ scores @ bread) * g / (g - 1))
    out = {r: (b[i], se[i], 2 * norm.sf(abs(b[i] / se[i]))) for i, r in enumerate(regressors)}
    out["_n"] = (len(d), int(d["ai"].sum()), g)
    return out


def estimates(df):
    d = df[df["window"].isin(["pre", "post"])].copy()
    fe = d["stack"] + "|" + d["subreddit"] + "|" + d["window"]
    post, treated = (d["window"] == "post").astype(float), d["treated"].astype(float)
    d = d.assign(ai_x_post=d["ai"] * post, ai_x_treated=d["ai"] * treated, ai_x_treated_x_post=d["ai"] * treated * post)
    rows = []
    for y, label in [("log_score", "log(1 + score) at 1-3 days"),
                     ("log_score_any_age", "log(1 + score), any snapshot at least a day old"),
                     ("log_comments", f"log(1 + comments in {COMMENT_DAYS} days)"),
                     ("callout", "called out as AI (share of posts)")]:
        for spec, regs, term in [("AI penalty", ["ai"], "ai"),
                                 ("change in the AI penalty at a ban", ["ai", "ai_x_post", "ai_x_treated", "ai_x_treated_x_post"],
                                  "ai_x_treated_x_post")]:
            r = ols_fe(d, y, regs, fe)
            b, se, p = r[term]
            n, n_ai, g = r["_n"]
            rows.append({"outcome": label, "spec": spec, "coef": b, "se": se, "ci_low": b - 1.96 * se,
                         "ci_high": b + 1.96 * se, "p": p, "posts": n, "flagged_posts": n_ai, "subreddits": g})
    return pd.DataFrame(rows)


def summary(df):
    rows = []
    for (role, window, ai), g in df.groupby(["role", "window", "ai"]):
        rows.append({"role": role, "window": window, "flagged": "flagged AI" if ai else "not flagged", "posts": len(g),
                     "recaptured": int(g["recaptured"].sum()), "median_score": g.loc[g["recaptured"], "score_snapshot"].median(),
                     "median_comments": g["comments"].median(), "callout_pct": 100 * g["callout"].mean()})
    return pd.DataFrame(rows)


def callout_sample():
    """Every comment the pattern matches that is not yet in CODES, for coding by hand. The pattern matches few
    comments (42 in November 2026), so every match is coded: callout = 1 only if the comment says the post itself is
    AI-written (not another comment, not AI in general). Writes data/derived/callout_uncoded.csv; add its rows to
    CODES with callout and note filled in."""
    df, _ = load()
    codes, rows = load_codes(), []
    for post_id, ai in df[["id", "ai"]].itertuples(index=False):
        path = COMMENTS / f"{post_id}.json"
        for c in json.loads(path.read_text()) if path.exists() else []:
            if c.get("author") not in SKIP_AUTHORS and is_callout(c.get("body")) and c["id"] not in codes:
                rows.append({"comment_id": c["id"], "post_id": post_id, "post_flagged": ai, "parent_id": c["parent_id"],
                             "comment": (c.get("body") or "").replace("\n", " ")})
    pd.DataFrame(rows).to_csv(ROOT / "data" / "derived" / "callout_uncoded.csv", index=False)
    print(f"{len(rows)} matching comments not yet coded; written to data/derived/callout_uncoded.csv")


def main():
    df = build()
    print(f"{len(df):,} posts; comments fetched for {int(df['fetched'].sum()):,}; "
          f"comment outcomes known for {int(df['comments'].notna().sum()):,}; "
          f"re-captured {int(df['recaptured'].sum()):,}")
    pd.set_option("display.width", 200)
    s = summary(df)
    s.round(3).to_csv(OUTPUT / "ban_readers_summary.csv", index=False)
    print(s.round(2).to_string(index=False))
    est = estimates(df)
    est.round(4).to_csv(OUTPUT / "ban_readers_estimates.csv", index=False)
    print(est.round(3).to_string(index=False))
    export_paper(df, est)


def export_paper(df, est):
    """Table 6 (the scored Reddit text posts), Table 11 (reader responses) and the numbers the text quotes."""
    groups = [df[df["treated"]], df[~df["treated"]], df]
    after = lambda g: g[g["window"].isin(["pre", "post"])]
    miqr = lambda x: f"{pr.count(x.median())} ({pr.count(x.quantile(0.25))}-{pr.count(x.quantile(0.75))})"
    each = lambda f: [f(g) for g in groups]
    pr.tabular("reddit-summary", pr.wrap("5.2cm") + "lll", ["", "Banned Subreddits", "Comparison Subreddits", "All"], [
        ["Subreddits", *each(lambda g: pr.count(g["subreddit"].nunique()))],
        ["Posts scored", *each(lambda g: pr.count(len(g)))],
        ["Of which: March-August 2022 (before ChatGPT)", *each(lambda g: pr.count((g["window"] == "baseline").sum()))],
        ["Of which: 6 months before the ban", *each(lambda g: pr.count((g["window"] == "pre").sum()))],
        ["Of which: 6 months after the ban", *each(lambda g: pr.count((g["window"] == "post").sum()))],
        ["Words (Median (IQR))", *each(lambda g: miqr(g["n_words"]))],
        ["labeled AI, after ChatGPT (\\%)", *each(lambda g: pr.num(100 * after(g)["ai"].mean()))],
        ["labeled Mixed (\\%)", *each(lambda g: pr.num(100 * (g["prediction_short"] == "Mixed").mean()))],
        ["Removed by a moderator (\\%)", *each(lambda g: pr.num(100 * g["removed_any"].mean()))],
        ["Score (Median (IQR))", *each(lambda g: miqr(g.loc[g["recaptured"], "score_snapshot"]))],
        ["Comments within 7 days (Median (IQR))", *each(lambda g: miqr(g["comments"].dropna()))],
        # Any comment the archive records, at any time and by anyone (the comment counts above are narrower).
        ["Posts with at least one comment (\\%)", *each(lambda g: pr.num(100 * (g["num_comments"] > 0).mean()))],
        ["Posts called out as AI by a commenter", *each(lambda g: pr.count(g["callout"].sum()))]])

    e = est.set_index(["outcome", "spec"])
    outcomes = [("Log(1 + score) 1-3 days", "log(1 + score) at 1-3 days", 1, 2),
                ("Log(1 + comments) First week", f"log(1 + comments in {COMMENT_DAYS} days)", 1, 2),
                ("Called out (\\%)", "called out as AI (share of posts)", 100, 1)]
    rows = []
    for label, key, scale, d in outcomes:
        a, b = e.loc[(key, "AI penalty")], e.loc[(key, "change in the AI penalty at a ban")]
        rows.append([label, pr.num(scale * a["coef"], d, sign=True), pr.ci(scale * a["ci_low"], scale * a["ci_high"], d),
                     pr.num(scale * b["coef"], d, sign=True), pr.ci(scale * b["ci_low"], scale * b["ci_high"], d),
                     f"{pr.count(a['posts'])} ({pr.count(a['flagged_posts'])})"])
    pr.tabular("readers", pr.wrap("3cm") + "lllll", ["Outcome", "labeled vs Other", "CI", "Ban", "CI", "Posts (labeled)"], rows)

    score = e.loc[(outcomes[0][1], "AI penalty")]
    comments = e.loc[(outcomes[1][1], "AI penalty")]
    comments_ban = e.loc[(outcomes[1][1], "change in the AI penalty at a ban")]
    d = after(df)
    flagged, other = d[d["ai"] == 1], d[d["ai"] == 0]
    codes = pd.read_csv(CODES)
    pr.stats({
        "readers-posts-with-comments": pr.count(df["fetched"].sum()),
        "readers-score-posts": pr.count(score["posts"]),
        "readers-score-posts-all": pr.count(df["recaptured"].sum()),
        "readers-callout-matches": pr.count(len(codes)), "readers-callout-confirmed": pr.count(codes["callout"].sum()),
        "readers-callout-rejected": pr.count(len(codes) - codes["callout"].sum()),
        "readers-callout-posts": pr.count(df["callout"].sum()),
        "readers-labeled-after-pct": pr.pct(100 * d["ai"].mean()),
        "readers-removed-pct": pr.pct(100 * df["removed_any"].mean()),
        "readers-comments-pct": pr.pct(-100 * np.expm1(comments["coef"]), d=0),
        "readers-comments": pr.num(comments["coef"], 2), "readers-comments-ci": pr.ci(comments["ci_low"], comments["ci_high"], 2),
        "readers-score": pr.num(score["coef"], 2), "readers-score-ci": pr.ci(score["ci_low"], score["ci_high"], 2),
        "readers-callout-flagged-pct": pr.pct(100 * flagged["callout"].mean()),
        "readers-callout-flagged": f"{pr.count(flagged['callout'].sum())}/{pr.count(len(flagged))}",
        "readers-callout-other-pct": pr.pct(100 * other["callout"].mean(), d=2),
        "readers-callout-other": f"{pr.count(other['callout'].sum())}/{pr.count(len(other))}",
        "readers-comments-ban": pr.num(comments_ban["coef"], 2, sign=True),
        "readers-comments-ban-ci": pr.ci(comments_ban["ci_low"], comments_ban["ci_high"], 2),
        "readers-flagged-pre-banned": pr.count(d[d["treated"] & (d["window"] == "pre")]["ai"].sum()),
    })


if __name__ == "__main__":
    callout_sample() if sys.argv[1:] == ["callouts"] else main()
