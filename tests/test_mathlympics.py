def session(**overrides):
    data = {
        "category": "2x1",
        "set_size": 40,
        "score": 40,
        "accuracy": 1.0,
        "total_time_ms": 60_000,
        "avg_time_ms": 1_500,
        "detail": [{"question": "47 × 8", "correctAnswer": 376, "userAnswer": 376, "isCorrect": True, "timeMs": 1500}],
    }
    data.update(overrides)
    return data


def test_first_perfect_marathon_session_awards_badges(client, make_user):
    user = make_user()
    h = user["headers"]

    res = client.post("/api/mathlympics/submit", headers=h, json=session())
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["category"] == "2x1" and body["score"] == 40

    ids = {b["id"] for b in body["new_badges"]}
    assert ids == {
        "mathlympics_first_session",
        "mathlympics_2x1_perfect",
        "mathlympics_speed_demon",
        "mathlympics_40_set",
        "medal_gold",
    }
    medal = next(b for b in body["new_badges"] if b["id"] == "medal_gold")
    assert medal["metadata"] == {"category": "2x1"}

    # 10 + 10 + 50 + 50 + 200
    assert client.get("/api/auth/profile", headers=h).json()["xp"] == 320

    # Same achievements again: nothing new, XP unchanged.
    again = client.post("/api/mathlympics/submit", headers=h, json=session())
    assert again.status_code == 201
    assert again.json()["new_badges"] == []
    assert client.get("/api/auth/profile", headers=h).json()["xp"] == 320

    # Medal metadata is returned so the dashboard can show the category.
    earned = client.get("/api/badges", headers=h).json()
    gold = [b for b in earned if b["id"] == "medal_gold"]
    assert len(gold) == 1 and gold[0]["metadata"] == {"category": "2x1"}


def test_medal_per_category(client, make_user):
    user = make_user()
    h = user["headers"]
    client.post("/api/mathlympics/submit", headers=h, json=session(category="2x1"))
    res = client.post("/api/mathlympics/submit", headers=h, json=session(category="squaring"))
    golds = [b for b in res.json()["new_badges"] if b["id"] == "medal_gold"]
    assert golds and golds[0]["metadata"] == {"category": "squaring"}


def test_imperfect_slow_session(client, make_user):
    user = make_user()
    res = client.post(
        "/api/mathlympics/submit",
        headers=user["headers"],
        json=session(set_size=10, score=7, accuracy=0.7, total_time_ms=90_000, avg_time_ms=9_000),
    )
    ids = {b["id"] for b in res.json()["new_badges"]}
    assert "mathlympics_2x1_perfect" not in ids
    assert "mathlympics_speed_demon" not in ids
    assert "mathlympics_40_set" not in ids
    assert "mathlympics_first_session" in ids


def test_submit_validation(client, make_user):
    h = make_user()["headers"]
    assert client.post("/api/mathlympics/submit", headers=h, json=session(category="5x5")).status_code == 422
    assert client.post("/api/mathlympics/submit", headers=h, json=session(set_size=15)).status_code == 422
    assert client.post("/api/mathlympics/submit", headers=h, json=session(accuracy=1.5)).status_code == 422
    assert client.post("/api/mathlympics/submit", headers=h, json=session(set_size=10, score=11)).status_code == 422


def test_leaderboard_and_history(client, make_user):
    fast = make_user(username="fast")
    slow = make_user(username="slow")

    client.post("/api/mathlympics/submit", headers=slow["headers"], json=session(set_size=10, score=10, total_time_ms=50_000))
    client.post("/api/mathlympics/submit", headers=fast["headers"], json=session(set_size=10, score=10, total_time_ms=20_000))
    client.post(
        "/api/mathlympics/submit",
        headers=fast["headers"],
        json=session(set_size=10, score=8, accuracy=0.8, total_time_ms=5_000),
    )

    board = client.get("/api/leaderboard", params={"category": "2x1", "set_size": 10}).json()
    # One row per player, ranked by their best run.
    assert [(e["rank"], e["username"]) for e in board] == [(1, "fast"), (2, "slow")]

    # Different filter -> empty
    assert client.get("/api/leaderboard", params={"category": "2x2", "set_size": 10}).json() == []
    assert client.get("/api/leaderboard", params={"category": "bogus"}).status_code == 422

    history = client.get("/api/mathlympics/history", params={"limit": 5}, headers=fast["headers"]).json()
    assert len(history) == 2
    assert history[0]["played_at"] >= history[1]["played_at"]


def test_leaderboard_ranks_each_players_best_run_once(client, make_user):
    alice = make_user("alice")
    bob = make_user("bob")
    params = {"category": "2x2", "set_size": 10}
    run = dict(category="2x2", set_size=10, detail=[])

    # Alice plays three times; only her best run (100%, 30s) should count.
    for acc, ms in [(0.8, 20_000), (1.0, 30_000), (0.9, 10_000)]:
        res = client.post("/api/mathlympics/submit", headers=alice["headers"],
                          json=session(**run, score=int(acc * 10), accuracy=acc, total_time_ms=ms, avg_time_ms=ms // 10))
        assert res.status_code == 201, res.text
    client.post("/api/mathlympics/submit", headers=bob["headers"],
                json=session(**run, score=10, accuracy=1.0, total_time_ms=40_000, avg_time_ms=4_000))

    board = client.get("/api/leaderboard", params=params).json()
    assert [(r["rank"], r["username"], r["accuracy"], r["total_time_ms"]) for r in board] == [
        (1, "alice", 1.0, 30_000),
        (2, "bob", 1.0, 40_000),
    ]
