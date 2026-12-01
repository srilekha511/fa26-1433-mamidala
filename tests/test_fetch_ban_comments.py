from fetch_ban_comments import post_comments


def fake_comments(items):
    """Fake comments/search for one post: newest first, at most `limit`, strictly before `before`."""
    def get(endpoint, params):
        hits = sorted((c for c in items if params.get("before") is None or c["created_utc"] < params["before"]),
                      key=lambda c: c["created_utc"], reverse=True)
        return hits[:params["limit"]]
    return get


def test_post_comments_pages_past_100_without_duplicates():
    items = [{"id": f"c{i}", "created_utc": 1000 + i // 3, "body": "x", "_meta": {"retrieved_2nd_on": 5}}
             for i in range(250)]
    got = post_comments("p", get=fake_comments(items))
    assert len(got) == 250 and len({c["id"] for c in got}) == 250
    assert got[0]["retrieved_2nd_on"] == 5


def test_post_comments_single_page():
    items = [{"id": "a", "created_utc": 1, "body": "hi"}]
    assert [c["id"] for c in post_comments("p", get=fake_comments(items))] == ["a"]
