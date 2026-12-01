import numpy as np
import pandas as pd

from analyze_ban_readers import coded_callout, is_callout, ols_fe


def test_is_callout_catches_ai_accusations():
    for text in ["This is AI.", "Was this written by ChatGPT?", "Reads like it was written with an LLM",
                 "AI-generated slop", "did you use chatgpt for this", "obviously AI"]:
        assert is_callout(text), text


def test_is_callout_ignores_ordinary_comments():
    for text in ["Great post, thanks!", "I wrote a script for this", "Said the same thing yesterday",
                 "Maintenance is key here", "This is a good answer"]:
        assert not is_callout(text), text


def test_is_callout_catches_hand_checked_callouts():
    """Real call-outs from the 2026-11-13 hand check of data/derived/callout_check.csv."""
    for text in ["You really thought we wouldn't notice you used ChatGPT to write this? Come on, bro.",
                 "is this AI ?", "AI SLOP = CRINGE", "This is an ai", "AI generated  Mods ban this guy",
                 "Wth?? You used ChatGPT for this post lol definitely a terrible person to work with lol",
                 "This shit feels like it was written by a drunk AI. Writing is all over the place",
                 "this feels weirdly like it was written by ChatGPT lmao",
                 "That's because it is AI. I checked out some of OP's posts in other subs",
                 "This is literally ChatGPT produced lyrics",
                 "This looks like it was written by AI.  If not, then your writing style comes across as disingenuous.",
                 "It reads like some ChatGPT blurb for now.", "Did you use ChatGPT to write this? Lol",
                 "it is incredibly easy to tell when something's been written  by ChatGPT in its wooden language"]:
        assert is_callout(text), text


def test_is_callout_ignores_hand_checked_false_positives():
    """Comments that matched the first pattern but do not say the post is AI-written: rule debates, own use, ads."""
    for text in ["I know it sounds cliche but ChatGPT is your friend with unity.",
                 "It gives me joy to send email responses that are OBVIOUSLY chatgpt.",
                 "No, AI should be forbidden. It's no shame to be bad at something.",
                 "But you got different kinds of AI-generated art. AI-generated art that is just standing there is useless.",
                 "AI generated drek needs to go. If someone can't be bothered to create it by hand, I cannot consume it.",
                 "This is the AI CONTACTS ASSISTANT I built for my LinkedIn network.",
                 "That's because AI is cheaper and they simply don't care",
                 "Might be cool to have another sub dedicated to worldbuilding via AI generated images",
                 "AI content is not permitted on this sub. We have voted to block AI generated content."]:
        assert not is_callout(text), text


def test_coded_callout_uses_hand_codes_and_falls_back_to_the_pattern():
    codes = {"c1": 1, "c2": 0}
    assert coded_callout({"id": "c1", "body": "This is AI."}, codes)
    assert not coded_callout({"id": "c2", "body": "This is AI."}, codes)  # matched, coded not a call-out
    assert coded_callout({"id": "c3", "body": "This is AI."}, codes)  # uncoded match: the pattern decides
    assert not coded_callout({"id": "c1", "body": "Great post"}, codes)  # code applies only to matches


def test_ols_fe_recovers_a_within_group_gap():
    rng = np.random.default_rng(0)
    n = 4000
    d = pd.DataFrame({"subreddit": rng.choice([f"s{i}" for i in range(40)], n), "ai": (rng.random(n) < 0.2).astype(float)})
    level = d["subreddit"].map({f"s{i}": rng.normal() for i in range(40)})
    d["y"] = level - 0.5 * d["ai"] + rng.normal(scale=0.5, size=n)
    r = ols_fe(d, "y", ["ai"], d["subreddit"])
    b, se, p = r["ai"]
    assert abs(b + 0.5) < 3 * se and p < 0.001
