def test_lessons_catalog_is_public_and_ordered(client):
    res = client.get("/api/lessons")
    assert res.status_code == 200
    lessons = res.json()
    assert len(lessons) == 10
    assert [lesson["sort_order"] for lesson in lessons] == sorted(lesson["sort_order"] for lesson in lessons)


def test_complete_lesson_awards_badge_once(client, make_user):
    user = make_user()
    h = user["headers"]

    first = client.post("/api/lessons/progress", headers=h, json={"lesson_id": "multiples_11", "quiz_score": 10})
    assert first.status_code == 201, first.text
    body = first.json()
    assert body["completed"] is True
    assert [b["id"] for b in body["new_badges"]] == ["lesson_multiples_11"]
    assert client.get("/api/auth/profile", headers=h).json()["xp"] == 50

    # Re-taking a finished lesson used to crash (upsert conflict); now it's a no-op for badges/XP.
    again = client.post("/api/lessons/progress", headers=h, json={"lesson_id": "multiples_11", "quiz_score": 10})
    assert again.status_code == 201, again.text
    assert again.json()["new_badges"] == []
    assert client.get("/api/auth/profile", headers=h).json()["xp"] == 50

    progress = client.get("/api/lessons/progress", headers=h).json()
    assert len(progress) == 1 and progress[0]["lesson_id"] == "multiples_11"


def test_unknown_lesson_is_404(client, make_user):
    user = make_user()
    res = client.post("/api/lessons/progress", headers=user["headers"], json={"lesson_id": "nope", "quiz_score": 10})
    assert res.status_code == 404


def test_completing_all_lessons_awards_scholar(client, make_user):
    user = make_user()
    h = user["headers"]
    lesson_ids = [lesson["id"] for lesson in client.get("/api/lessons").json()]

    awarded = []
    for lesson_id in lesson_ids:
        res = client.post("/api/lessons/progress", headers=h, json={"lesson_id": lesson_id, "quiz_score": 10})
        assert res.status_code == 201, res.text
        awarded += [b["id"] for b in res.json()["new_badges"]]

    assert "milestone_all_lessons" in awarded
    assert awarded.count("milestone_all_lessons") == 1
    # 10 lessons x 50 XP + 500 XP scholar badge
    assert client.get("/api/auth/profile", headers=h).json()["xp"] == 10 * 50 + 500

    badges = client.get("/api/badges", headers=h).json()
    assert len(badges) == 11
