"""Write the Substack tables and numbers the paper reads (Section 5 and the Substack results).

Usage: python3 code/analyze_substack_paper.py   (after analyze_substack_sample.py; needs the API scores from
       score_substack_off.py, engagement and comments from fetch_substack_engagement.py)

Uses the same loaders and definitions as analyze_substack_sample.py and analyze_substack_readers.py, so every value
matches their CSVs. Writes, for paper/paper-latex.tex:
  output/substack-sample.tex      sample by category
  output/substack-summary.tex     summary statistics by detection status
  output/substack-ai.tex          AI share by publication pattern
  output/substack-engagement.tex  engagement within publications
  output/substack-*.txt           the numbers the text quotes

Each post's AI score is the reader scan for scannable posts and the Pangram API for posts with detection off, as in
analyze_substack_readers.build. "Mostly AI" is a score of at least AI_FLAG (50).
"""

import numpy as np
import pandas as pd

import analyze_substack_readers as r
import analyze_substack_sample as a
from paper_results import ci, count, num, p_text, p_value, pct, stats, tabular

CHECK_DAY = "2026-11-12"  # the last day of checking; posts checked then are compared with earlier ones
NEAR_ZERO = 5  # a publication "scored near 0%" if its mean AI score is below this


def share(x):
    return 100 * float(np.mean(x)) if len(x) else np.nan


def half_up(x):
    """Round halves up (22.5 -> 23), as the draft did; count() rounds halves to even."""
    return count(np.floor(x + 0.5))


def med_iqr(s):
    s = pd.to_numeric(s).dropna()
    return f"{half_up(s.median())} ({half_up(s.quantile(.25))}-{half_up(s.quantile(.75))})"


def n_share(flags):
    return f"{int(flags.sum())} ({pct(share(flags), 0)})"


def load():
    """Coded posts (all rows), eligible posts with scores and engagement, publications, API scores, comments."""
    df = a.load()
    df["labels"] = np.where(df["after_labels"], "after", "before")
    scores = pd.read_csv(a.API_SCORES, dtype={"id": str})
    eng = pd.read_csv(r.ENGAGEMENT, dtype={"post_id": str})
    comments, codes = r.load_comments(), r.load_codes()
    e = r.build(df, scores, eng, comments, codes)
    e["off_b"] = e["off"] == 1
    e["mostly_ai"] = e["score"] >= a.AI_FLAG
    e["note"] = e["statement"] == "yes"
    e["age"] = (pd.to_datetime(e["fetched_at"]) - pd.to_datetime(e["post_date"])).dt.days
    pubs = a.publications(df)
    pubs["mean_score"] = pubs["publication"].map(e.groupby("publication")["score"].mean())
    api = df.merge(scores[["id", "fraction_ai"]], left_on="post_id", right_on="id")
    api["api"] = 100 * api["fraction_ai"]
    api["pattern"] = api["publication"].map(pubs.set_index("publication")["pattern"])
    return df, e, pubs, api, comments


def sample_table(e, pubs):
    rows = []
    for cat, g in list(e.groupby("category")) + [("All", e)]:
        p = pubs if cat == "All" else pubs[pubs["category"] == cat]
        ai = g[g["mostly_ai"]]
        rows.append([cat.replace("&", r"\&"), count(g["publication"].nunique()), count(len(g)),
                     pct(share(g["off_b"]), 0), count((p["n_off"] > 0).sum()), count(p["statement"].sum()),
                     pct(share(g["mostly_ai"]), 0), pct(share(ai["off_b"]), 0)])
    header = ["Category", "Publications", "Posts", r"\makecell{Detection\\Off}", r"\makecell{Publications\\ever Off}",
              "Note", r"\makecell{Posts\\$\geq$50\% AI}", r"\makecell{Posts\\detection Off}"]
    tabular("substack-sample", "lccccccc", header, rows, size="small")


def summary_table(e):
    groups = [e[~e["off_b"]], e[e["off_b"]], e]
    row = lambda label, f: [label] + [f(g) for g in groups]
    rows = [
        row("Publications", lambda g: count(g["publication"].nunique())),
        row("Posts", lambda g: count(len(g))),
        row("Words (Median (IQR))", lambda g: med_iqr(g["wordcount"])),
        row("AI proportion of text (Mean (SD))", lambda g: f"{pct(g['score'].mean(), 0)} ({g['score'].std():.0f})"),
        row(r"Posts $\geq$50\% AI", lambda g: n_share(g["mostly_ai"])),
        row("Posts with a `How I make this' note", lambda g: n_share(g["note"])),
        row("Likes (Median (IQR))", lambda g: med_iqr(g["reaction_count"])),
        row("Comments (Median (IQR))", lambda g: med_iqr(g["comment_count"])),
        row("Restacks (Median (IQR))", lambda g: med_iqr(g["restacks"])),
        row("Days since posting at collection (Median)", lambda g: count(g["age"].median())),
        row("Posts called out as AI by a commenter", lambda g: count(g["callout"].sum())),
    ]
    tabular("substack-summary", "llll", ["", "Detection On", "Detection Off", "All"], rows, size="small")


def ai_table(e, pubs):
    pattern = e["publication"].map(pubs.set_index("publication")["pattern"])
    groups = [("Always on", (pattern == "always_on"), "Reader scan"),
              ("Switched (on)", (pattern == "switches") & ~e["off_b"], "Reader scan"),
              ("Switched (off)", (pattern == "switches") & e["off_b"], "API"),
              ("Always off", (pattern == "always_off"), "API")]
    rows = []
    for label, mask, by in groups:
        g = e[mask]
        rows.append([label, count(g["publication"].nunique()), count(len(g)), by, pct(g["score"].mean(), 0),
                     n_share(g["mostly_ai"])])
    header = ["Publications", "Number", "Posts", "Scored by", "Average AI per post", r"Posts $\geq$ 50\% AI"]
    tabular("substack-ai", "llllll", header, rows)


def engagement_table(est):
    w = est[est["spec"] == "within"].set_index(["outcome", "term"])
    rows = []
    for label, y in [("Likes", "log_likes"), ("Comments", "log_comments"), ("Restacks", "log_restacks")]:
        cells = [label]
        for term in ["off", "ai50"]:
            x = w.loc[(y, term)]
            cells += [num(x["coef"], 2, sign=True), ci(x["ci_low"], x["ci_high"], 2)]
        rows.append(cells)
    header = ["Outcome", "Detection off", "CI", r"Score $\geq$ 50\% AI", "CI"]
    tabular("substack-engagement", "lllll", header, rows)


def text_stats(df, e, pubs, api, comments, est):
    out = {}
    on, off = e[~e["off_b"]], e[e["off_b"]]
    pat = pubs.set_index("publication")["pattern"]
    e_pat = e["publication"].map(pat)

    # Sample (Section 5.1)
    dropped = df[~df["eligible"] & df["status"].eq("unavailable")]["unavailable_reason"].value_counts()
    out.update({"substack-drawn": count(len(df)), "substack-posts": count(len(e)),
                "substack-pubs": count(e["publication"].nunique()), "substack-off-n": count(off.shape[0]),
                "substack-on-n": count(on.shape[0]), "substack-unavailable-n": count(len(off) + dropped.sum()),
                "substack-dropped-n": count(dropped.sum()), "substack-dropped-paid": count(dropped.get("paid_only", 0)),
                "substack-dropped-short": count(dropped.get("too_short", 0)),
                "substack-dropped-launch": count(dropped.get("before_launch", 0)),
                "substack-dropped-failed": count(dropped.get("scan_failed", 0))})
    n_pat = pubs["pattern"].value_counts()
    out.update({"substack-always-off-pubs": count(n_pat.get("always_off", 0)),
                "substack-always-on-pubs": count(n_pat.get("always_on", 0)),
                "substack-switch-pubs": count(n_pat.get("switches", 0)),
                "substack-ever-off-pubs": count((pubs["n_off"] > 0).sum())})
    m = e.groupby(["publication", "after_labels"])["off"].mean().unstack()
    out["substack-labels-pubs"] = count(m.dropna().shape[0])

    # API against the reader scan (Section 5.1.3)
    both = api[api["status"] == "scannable"].dropna(subset=["ai_pct"])
    both_pat = both["pattern"]
    out.update({"substack-calib-n": count(len(both)),
                "substack-calib-switch-n": count((both_pat == "switches").sum()),
                "substack-calib-on-n": count((both_pat == "always_on").sum()),
                "substack-calib-corr": f"{np.corrcoef(both['api'], both['ai_pct'])[0, 1]:.2f}",
                "substack-calib-diff": num((both["api"] - both["ai_pct"]).mean(), 1),
                "substack-calib-agree": pct(share((both["api"] >= a.AI_FLAG) == (both["ai_pct"] >= a.AI_FLAG)), 0)})
    calib_on = both[both_pat == "always_on"]
    calib_sw = both[both_pat == "switches"]
    out.update({"substack-calib-on-api": pct(calib_on["api"].mean(), 0),
                "substack-calib-on-api-ai": pct(share(calib_on["api"] >= a.AI_FLAG), 0),
                "substack-calib-switch-api": pct(calib_sw["api"].mean(), 0)})

    # Engagement data (Section 5.1.4)
    has_comments = pd.to_numeric(e["comment_count"]).fillna(0) > 0
    saved = {p: cs for p, cs in comments.items() if p in set(e["post_id"])}
    matches = sum(r.is_callout(c.get("body")) for cs in saved.values() for c in cs)
    out.update({"substack-commented-posts": count(has_comments.sum()),
                "substack-comments-saved-posts": count((e["n_comments_saved"] > 0).sum()),
                "substack-comments-n": count(sum(len(cs) for cs in saved.values())),
                "substack-callout-matches": count(matches),
                "substack-callouts": count(e["callout"].sum())})

    # Summary (Section 5.1.5)
    out.update({"substack-words-median": count(e["wordcount"].astype(float).median()),
                "substack-likes-mean": count(e["reaction_count"].mean()),
                "substack-likes-median": count(e["reaction_count"].median()),
                "substack-off-ai-mean": pct(off["score"].mean(), 0), "substack-on-ai-mean": pct(on["score"].mean(), 0)})

    # Prediction 3
    est_s = pd.read_csv(a.OUT_DIR / "substack_estimates.csv").query("sample == 'all'").set_index("estimate")
    o = est_s.loc["off_share"]
    out.update({"substack-off-share": pct(100 * o["value"], 0),
                "substack-off-share-ci": f"[{pct(100 * o['ci_low'], 0)}, {pct(100 * o['ci_high'], 0)}]"})
    cat = e.groupby("category")["off_b"].mean() * 100
    for c, key in [("Finance", "finance"), ("Culture", "culture"), ("Fiction", "fiction")]:
        out[f"substack-off-{key}"] = pct(cat[c], 0)
    always_off = e[e_pat == "always_off"]
    sizes = always_off.groupby("publication").size()
    out.update({"substack-always-off-posts": count(len(always_off)),
                "substack-always-off-min": count(sizes.min()), "substack-always-off-max": count(sizes.max())})
    sw = pubs[pubs["pattern"] == "switches"]
    out["substack-switch-half-off"] = count((sw["n_off"] / sw["n_posts"] >= 0.5).sum())
    mostly = e[e["mostly_ai"]]
    out.update({"substack-off-mostly-ai": pct(share(off["mostly_ai"]), 0),
                "substack-on-mostly-ai": pct(share(on["mostly_ai"]), 0),
                "substack-mostly-ai-n": count(len(mostly)), "substack-mostly-ai-off-n": count(mostly["off_b"].sum()),
                "substack-mostly-ai-off-pct": pct(share(mostly["off_b"]), 0),
                "substack-other-n": count((~e["mostly_ai"]).sum()),
                "substack-other-off-pct": pct(share(e[~e["mostly_ai"]]["off_b"]), 0)})
    pub_mean = e.groupby("publication")["score"].mean()
    p_off, p_on = pub_mean[pat.reindex(pub_mean.index) == "always_off"], pub_mean[pat.reindex(pub_mean.index) == "always_on"]
    api_est = pd.read_csv(a.OUT_DIR / "substack_api_estimates.csv").set_index("estimate")
    out.update({"substack-always-off-mean": pct(p_off.mean(), 0), "substack-always-on-mean": pct(p_on.mean(), 0),
                "substack-always-off-p": p_text(api_est.loc["always_off_minus_always_on_reader", "p"]),
                "substack-api-diff": num(api_est.loc["always_off_minus_always_on_api", "value"], 0),
                "substack-api-diff-p": p_text(api_est.loc["always_off_minus_always_on_api", "p"]),
                "substack-always-off-over50": count((p_off > a.AI_FLAG).sum()),
                "substack-always-on-over50": count((p_on > a.AI_FLAG).sum())})
    s = api_est.loc["switchers_off_minus_on_api"]
    out.update({"substack-switch-diff": num(s["value"], 0), "substack-switch-p": p_text(s["p"]),
                "substack-switch-n": count(s["n"])})
    sw_api = api[api["pattern"] == "switches"].groupby(["publication", "off"])["api"].mean().unstack()
    d = (sw_api[True] - sw_api[False]).dropna()
    zero = sw_api.max(axis=1) < NEAR_ZERO
    out.update({"substack-switch-higher": count(((d > 0) & ~zero.reindex(d.index)).sum()),
                "substack-switch-zero": count(zero.reindex(d.index).sum()),
                "substack-switch-lower": count(((d < 0) & ~zero.reindex(d.index)).sum()),
                "substack-switch-higher-min": num(d[(d > 0) & ~zero.reindex(d.index)].min(), 0),
                "substack-switch-higher-max": num(d[(d > 0) & ~zero.reindex(d.index)].max(), 0),
                "substack-always-off-zero": count((p_off < NEAR_ZERO).sum()),
                "substack-switch-pub-zero": count((pub_mean[pat.reindex(pub_mean.index) == "switches"] < NEAR_ZERO).sum())})
    for c, key in [("Fiction", "fiction"), ("Culture", "culture")]:
        g = mostly[mostly["category"] == c]
        out[f"substack-mostly-ai-off-{key}"] = f"{int(g['off_b'].sum())}/{len(g)}"
    fin = e[e["category"] == "Finance"]
    fin_ai = fin[fin["mostly_ai"]]
    out.update({"substack-finance-mostly-ai": pct(share(fin["mostly_ai"]), 0),
                "substack-finance-mostly-ai-on": count((~fin_ai["off_b"]).sum()),
                "substack-finance-mostly-ai-n": count(len(fin_ai))})

    # Prediction 4
    win = e.groupby("window")["off_b"].mean() * 100
    lc = est_s.loc["labels_change"]
    out.update({"substack-off-jul": pct(win["jul21_aug"], 0), "substack-off-sep": pct(win["sep"], 0),
                "substack-off-oct": pct(win["oct"], 0), "substack-labels-change": num(100 * lc["value"], 0),
                "substack-labels-change-ci": f"[{num(100 * lc['ci_low'], 0)}, {num(100 * lc['ci_high'], 0)}]"})

    # Prediction 5
    w = est.set_index(["outcome", "spec", "term"])
    likes_off = w.loc[("log_likes", "within", "off")]
    between = w.loc[("log_likes", "between", "ai50")]
    label_p = est[(est["spec"] == "labels") & est["term"].str.contains(":")]["p"].min()
    summ = r.summary(e).set_index("group")
    out.update({"substack-likes-off-low": pct(100 * (np.exp(likes_off["ci_low"]) - 1), 0).replace("$-$", ""),
                "substack-likes-off-high": pct(100 * (np.exp(likes_off["ci_high"]) - 1), 0),
                "substack-likes-median-off": count(summ.loc["off", "median_likes"]),
                "substack-likes-median-human": count(summ.loc["on, score < 50", "median_likes"]),
                "substack-likes-median-ai": count(summ.loc["on, score >= 50", "median_likes"]),
                "substack-between-likes-pct": pct(100 * (1 - np.exp(between["coef"])), 0),
                "substack-between-likes": num(between["coef"], 2),
                "substack-between-likes-p": p_text(between["p"]),
                "substack-labels-int-p": p_value(label_p), "substack-after-n": count(e["after_labels"].sum())})

    # Limitations: within a publication, posts checked on the last day against those checked earlier
    def checkday(x):
        m = x.groupby(["publication", x["checked_on"] == CHECK_DAY])["off"].mean().unstack()
        return (m[True] - m[False]).dropna().mean() if {True, False} <= set(m.columns) else np.nan
    x = e.assign(off=e["off_b"].astype(float))
    lo, hi = a.bootstrap(x, checkday)
    out.update({"substack-checkday-diff": num(100 * checkday(x), 0),
                "substack-checkday-ci": f"{num(100 * lo, 0)} to {num(100 * hi, 0)}"})
    return out


def main():
    df, e, pubs, api, comments = load()
    est = pd.read_csv(a.OUT_DIR / "substack_readers_estimates.csv")
    sample_table(e, pubs)
    summary_table(e)
    ai_table(e, pubs)
    engagement_table(est)
    values = text_stats(df, e, pubs, api, comments, est)
    stats(values)
    for k, v in values.items():
        print(f"{k:34s} {v}")


if __name__ == "__main__":
    main()
