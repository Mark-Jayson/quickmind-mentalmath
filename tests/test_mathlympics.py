from tests.helpers import db_execute


def start(client, headers, category="2x1", set_size=40):
    res = client.post("/api/mathlympics/start", headers=headers, json={"category": category, "set_size": set_size})
    assert res.status_code == 201, res.text
    return res.json()


def answers_for(game_id):
    """Read the real answers straight from the database (players never see them)."""
    rows = db_execute("SELECT questions FROM mathlympics_games WHERE id = %s", (game_id,))
    return [q["answer"] for q in rows[0]["questions"]]


def play(client, headers, category="2x1", set_size=40, correct=None, ms_each=1500, real_seconds=None):
    """Start a game, answer it, and submit.

    correct: how many to get right (default: all).
    real_seconds: pretend the game started this long ago (default: matches ms_each).
    """
    game = start(client, headers, category, set_size)
    answers = answers_for(game["game_id"])
    n = len(answers)
    correct = n if correct is None else correct
    given = [a if i < correct else ("wrong" if isinstance(a, str) else a + 1) for i, a in enumerate(answers)]
    if real_seconds is None:
        real_seconds = n * ms_each / 1000 + 0.5
    db_execute(
        "UPDATE mathlympics_games SET started_at = now() - %s * interval '1 second' WHERE id = %s",
        (real_seconds, game["game_id"]),
    )
    return client.post(
        "/api/mathlympics/submit",
        headers=headers,
        json={"game_id": game["game_id"], "answers": given, "times_ms": [ms_each] * n},
    )


def test_questions_are_sent_without_answers(client, make_user):
    h = make_user()["headers"]
    game = start(client, h, "2x2", 10)
    assert len(game["questions"]) == 10
    for q in game["questions"]:
        assert set(q) == {"display", "text"}
        assert "×" in q["display"] and q["text"] is False

    calendar = start(client, h, "day_of_week", 10)
    assert all(q["text"] for q in calendar["questions"])


def test_first_perfect_marathon_session_awards_badges(client, make_user):
    h = make_user()["headers"]

    res = play(client, h)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["category"] == "2x1" and body["score"] == 40 and body["accuracy"] == 1.0
    assert body["total_time_ms"] == 60_000 and body["avg_time_ms"] == 1_500
    assert all(d["isCorrect"] for d in body["detail"])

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
    again = play(client, h)
    assert again.status_code == 201
    assert again.json()["new_badges"] == []
    assert client.get("/api/auth/profile", headers=h).json()["xp"] == 320


def test_medal_per_category(client, make_user):
    h = make_user()["headers"]
    play(client, h, category="2x1")
    res = play(client, h, category="squaring")
    golds = [b for b in res.json()["new_badges"] if b["id"] == "medal_gold"]
    assert golds and golds[0]["metadata"] == {"category": "squaring"}


def test_imperfect_slow_session(client, make_user):
    h = make_user()["headers"]
    res = play(client, h, set_size=10, correct=7, ms_each=9_000)
    body = res.json()
    assert body["score"] == 7 and abs(body["accuracy"] - 0.7) < 1e-6
    assert [d["isCorrect"] for d in body["detail"]] == [True] * 7 + [False] * 3

    ids = {b["id"] for b in body["new_badges"]}
    assert "mathlympics_2x1_perfect" not in ids
    assert "mathlympics_speed_demon" not in ids
    assert "mathlympics_40_set" not in ids
    assert "mathlympics_first_session" in ids


def test_calendar_answers_are_marked_by_the_server(client, make_user):
    h = make_user()["headers"]
    game = start(client, h, "day_of_week", 10)
    answers = answers_for(game["game_id"])
    given = [a.upper() if i % 2 else a for i, a in enumerate(answers)]  # case doesn't matter
    given[0] = "Funday"
    res = client.post("/api/mathlympics/submit", headers=h,
                      json={"game_id": game["game_id"], "answers": given, "times_ms": [3000] * 10})
    assert res.status_code == 201
    assert res.json()["score"] == 9


def test_scores_and_times_cannot_be_faked(client, make_user):
    h = make_user()["headers"]

    # Claiming 1 ms per question but submitting instantly: the time is raised
    # to the minimum humanly possible (0.4 s per question).
    game = start(client, h, "2x2", 10)
    res = client.post("/api/mathlympics/submit", headers=h, json={
        "game_id": game["game_id"], "answers": answers_for(game["game_id"]), "times_ms": [1] * 10})
    assert res.json()["total_time_ms"] == 4_000

    # Claiming 1 s in total for a game that really took 60 s: the server's
    # clock wins (minus a little network delay).
    res = play(client, h, "2x2", 10, ms_each=100, real_seconds=60)
    assert 57_900 <= res.json()["total_time_ms"] <= 58_100

    # The old "send your own score" request no longer works.
    forged = client.post("/api/mathlympics/submit", headers=h, json={
        "category": "2x2", "set_size": 10, "score": 10, "accuracy": 1.0, "total_time_ms": 1, "avg_time_ms": 1})
    assert forged.status_code == 422


def test_each_game_can_be_submitted_once_by_its_owner(client, make_user):
    alice = make_user("alice")["headers"]
    bob = make_user("bob")["headers"]
    game = start(client, alice, "2x1", 10)
    payload = {"game_id": game["game_id"], "answers": answers_for(game["game_id"]), "times_ms": [2000] * 10}

    assert client.post("/api/mathlympics/submit", headers=bob, json=payload).status_code == 404

    # Wrong number of answers is rejected and the game stays open.
    short = {**payload, "answers": payload["answers"][:9], "times_ms": [2000] * 9}
    assert client.post("/api/mathlympics/submit", headers=alice, json=short).status_code == 422

    assert client.post("/api/mathlympics/submit", headers=alice, json=payload).status_code == 201
    assert client.post("/api/mathlympics/submit", headers=alice, json=payload).status_code == 404


def test_start_validation(client, make_user):
    h = make_user()["headers"]
    assert client.post("/api/mathlympics/start", headers=h, json={"category": "5x5", "set_size": 10}).status_code == 422
    assert client.post("/api/mathlympics/start", headers=h, json={"category": "2x1", "set_size": 15}).status_code == 422
    assert client.post("/api/mathlympics/start", json={"category": "2x1", "set_size": 10}).status_code == 401


def test_leaderboard_and_history(client, make_user):
    fast = make_user(username="fast")["headers"]
    slow = make_user(username="slow")["headers"]

    play(client, slow, set_size=10, ms_each=5_000)
    play(client, fast, set_size=10, ms_each=2_000)
    play(client, fast, set_size=10, correct=8, ms_each=500)

    board = client.get("/api/leaderboard", params={"category": "2x1", "set_size": 10}).json()
    # One row per player, ranked by their best run.
    assert [(e["rank"], e["username"]) for e in board] == [(1, "fast"), (2, "slow")]
    # Real names and photos are never part of the public board.
    assert set(board[0]) == {"rank", "username", "is_me", "score", "accuracy", "total_time_ms", "played_at"}

    # Different filter -> empty
    assert client.get("/api/leaderboard", params={"category": "2x2", "set_size": 10}).json() == []
    assert client.get("/api/leaderboard", params={"category": "bogus"}).status_code == 422

    history = client.get("/api/mathlympics/history", params={"limit": 5}, headers=fast).json()
    assert len(history) == 2
    assert history[0]["played_at"] >= history[1]["played_at"]


def test_leaderboard_ranks_each_players_best_run_once(client, make_user):
    alice = make_user("alice")["headers"]
    bob = make_user("bob")["headers"]

    # Alice plays three times; only her best run (100%, 30s) should count.
    play(client, alice, "2x2", 10, correct=8, ms_each=2_000)
    play(client, alice, "2x2", 10, ms_each=3_000)
    play(client, alice, "2x2", 10, correct=9, ms_each=1_000)
    play(client, bob, "2x2", 10, ms_each=4_000)

    board = client.get("/api/leaderboard", params={"category": "2x2", "set_size": 10}).json()
    assert [(r["rank"], r["username"], r["accuracy"], r["total_time_ms"]) for r in board] == [
        (1, "alice", 1.0, 30_000),
        (2, "bob", 1.0, 40_000),
    ]


def test_hidden_players_keep_their_rank_but_not_their_name(client, make_user):
    shy = make_user("shy")["headers"]
    other = make_user("other")["headers"]
    play(client, shy, "2x1", 10, ms_each=1_000)
    play(client, other, "2x1", 10, ms_each=2_000)
    assert client.put("/api/auth/profile", headers=shy, json={"leaderboard_visible": False}).status_code == 200

    params = {"category": "2x1", "set_size": 10}
    public = client.get("/api/leaderboard", params=params).json()
    assert [(r["rank"], r["username"], r["is_me"]) for r in public] == [(1, None, False), (2, "other", False)]

    # The hidden player still sees themselves.
    own = client.get("/api/leaderboard", params=params, headers=shy).json()
    assert [(r["username"], r["is_me"]) for r in own] == [("shy", True), ("other", False)]
