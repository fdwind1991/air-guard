from air_guard.project.candidates import find_candidate, load_candidates, upsert_candidates, write_candidates


def test_candidates_upsert_and_persist(tmp_path):
    discovered = [{"file": "src/rules.py", "line": 1, "reason": "rule", "status": "pending"}]
    data = upsert_candidates({"candidates": []}, discovered)
    assert data["candidates"][0]["id"] == "CAND-0001"
    assert find_candidate(data, "CAND-0001")
    path = tmp_path / "air" / "contract_candidates.json"
    write_candidates(path, data)
    assert load_candidates(path)["candidates"][0]["id"] == "CAND-0001"


def test_rejected_candidate_is_not_recreated_when_recorded():
    existing = {
        "candidates": [
            {
                "id": "CAND-0001",
                "status": "rejected",
                "file": "src/rules.py",
                "line": 1,
                "reason": "rule",
            }
        ]
    }
    discovered = [{"file": "src/rules.py", "line": 1, "reason": "rule", "status": "pending"}]
    data = upsert_candidates(existing, discovered)
    assert len(data["candidates"]) == 1
    assert data["candidates"][0]["status"] == "rejected"
