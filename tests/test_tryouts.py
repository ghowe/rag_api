import datetime
import os

import jwt
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _auth_headers():
    jwt_secret = "testsecret"
    os.environ["JWT_SECRET"] = jwt_secret
    payload = {
        "id": "tryout-user",
        "exp": datetime.datetime.now(datetime.timezone.utc)
        + datetime.timedelta(hours=1),
    }
    token = jwt.encode(payload, jwt_secret, algorithm="HS256")
    return {"Authorization": f"Bearer {token}"}


def test_tryout_workflow_and_rankings():
    headers = _auth_headers()
    response = client.post(
        "/tryouts", json={"name": "Winter Tryouts", "start_date": "2026-01-17"}, headers=headers
    )
    assert response.status_code == 201, response.text
    tryout_id = response.json()["id"]

    team_a = client.post(
        f"/tryouts/{tryout_id}/teams", json={"name": "Team A"}, headers=headers
    ).json()
    team_b = client.post(
        f"/tryouts/{tryout_id}/teams", json={"name": "Team B"}, headers=headers
    ).json()

    alice = client.post(
        f"/tryouts/{tryout_id}/players",
        json={"first_name": "Alice", "last_name": "Ace", "team_id": team_a["id"]},
        headers=headers,
    ).json()
    bob = client.post(
        f"/tryouts/{tryout_id}/players",
        json={"first_name": "Bob", "last_name": "Bolt", "team_id": team_b["id"]},
        headers=headers,
    ).json()
    cara = client.post(
        f"/tryouts/{tryout_id}/players",
        json={"first_name": "Cara", "last_name": "Cross", "team_id": team_b["id"]},
        headers=headers,
    ).json()

    coach_a = client.post(
        f"/tryouts/{tryout_id}/coaches",
        json={"first_name": "Chris", "last_name": "Coach"},
        headers=headers,
    ).json()
    coach_b = client.post(
        f"/tryouts/{tryout_id}/coaches",
        json={"first_name": "Pat", "last_name": "Pitch"},
        headers=headers,
    ).json()

    speed = client.post(
        f"/tryouts/{tryout_id}/criteria",
        json={"name": "Speed", "max_score": 5, "weight": 1.0},
        headers=headers,
    ).json()
    technique = client.post(
        f"/tryouts/{tryout_id}/criteria",
        json={"name": "Technique", "max_score": 5, "weight": 1.0},
        headers=headers,
    ).json()

    pod_w1_a = client.post(
        f"/tryouts/{tryout_id}/pods", json={"name": "Pod 1", "week": 1}, headers=headers
    ).json()
    pod_w1_b = client.post(
        f"/tryouts/{tryout_id}/pods", json={"name": "Pod 2", "week": 1}, headers=headers
    ).json()
    pod_w2_a = client.post(
        f"/tryouts/{tryout_id}/pods", json={"name": "Pod 3", "week": 2}, headers=headers
    ).json()
    pod_w2_b = client.post(
        f"/tryouts/{tryout_id}/pods", json={"name": "Pod 4", "week": 2}, headers=headers
    ).json()

    assign_w1_a = client.put(
        f"/tryouts/{tryout_id}/pods/{pod_w1_a['id']}/assignment",
        json={"player_ids": [alice["id"], bob["id"]], "coach_id": coach_a["id"]},
        headers=headers,
    )
    assert assign_w1_a.status_code == 200, assign_w1_a.text
    assign_w1_b = client.put(
        f"/tryouts/{tryout_id}/pods/{pod_w1_b['id']}/assignment",
        json={"player_ids": [cara["id"]], "coach_id": coach_b["id"]},
        headers=headers,
    )
    assert assign_w1_b.status_code == 200, assign_w1_b.text
    assign_w2_a = client.put(
        f"/tryouts/{tryout_id}/pods/{pod_w2_a['id']}/assignment",
        json={"player_ids": [alice["id"], cara["id"]], "coach_id": coach_b["id"]},
        headers=headers,
    )
    assert assign_w2_a.status_code == 200, assign_w2_a.text
    assign_w2_b = client.put(
        f"/tryouts/{tryout_id}/pods/{pod_w2_b['id']}/assignment",
        json={"player_ids": [bob["id"]], "coach_id": coach_a["id"]},
        headers=headers,
    )
    assert assign_w2_b.status_code == 200, assign_w2_b.text

    score_payloads = [
        {
            "player_id": alice["id"],
            "pod_id": pod_w1_a["id"],
            "coach_id": coach_a["id"],
            "week": 1,
            "scores": [
                {"criterion_id": speed["id"], "score": 5},
                {"criterion_id": technique["id"], "score": 5},
            ],
        },
        {
            "player_id": bob["id"],
            "pod_id": pod_w1_a["id"],
            "coach_id": coach_a["id"],
            "week": 1,
            "scores": [
                {"criterion_id": speed["id"], "score": 3},
                {"criterion_id": technique["id"], "score": 3},
            ],
        },
        {
            "player_id": cara["id"],
            "pod_id": pod_w1_b["id"],
            "coach_id": coach_b["id"],
            "week": 1,
            "scores": [
                {"criterion_id": speed["id"], "score": 4},
                {"criterion_id": technique["id"], "score": 4},
            ],
        },
        {
            "player_id": alice["id"],
            "pod_id": pod_w2_a["id"],
            "coach_id": coach_b["id"],
            "week": 2,
            "scores": [
                {"criterion_id": speed["id"], "score": 4},
                {"criterion_id": technique["id"], "score": 4},
            ],
        },
        {
            "player_id": bob["id"],
            "pod_id": pod_w2_b["id"],
            "coach_id": coach_a["id"],
            "week": 2,
            "scores": [
                {"criterion_id": speed["id"], "score": 2},
                {"criterion_id": technique["id"], "score": 2},
            ],
        },
        {
            "player_id": cara["id"],
            "pod_id": pod_w2_a["id"],
            "coach_id": coach_b["id"],
            "week": 2,
            "scores": [
                {"criterion_id": speed["id"], "score": 5},
                {"criterion_id": technique["id"], "score": 4},
            ],
        },
    ]

    for payload in score_payloads:
        assessment_response = client.post(
            f"/tryouts/{tryout_id}/assessments", json=payload, headers=headers
        )
        assert assessment_response.status_code == 201, assessment_response.text

    rankings_response = client.get(
        f"/tryouts/{tryout_id}/rankings?group_size=2", headers=headers
    )
    assert rankings_response.status_code == 200, rankings_response.text
    rankings_data = rankings_response.json()

    rankings = rankings_data["rankings"]
    assert [player["player_id"] for player in rankings] == [
        alice["id"],
        cara["id"],
        bob["id"],
    ]

    groups = rankings_data["groups"]
    assert groups[0]["player_ids"] == [alice["id"], cara["id"]]
    assert groups[1]["player_ids"] == [bob["id"]]
