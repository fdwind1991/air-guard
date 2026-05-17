from air_guard.core.hashing import hash_json, sha256_text, stable_json


def test_hashing_is_stable():
    assert stable_json({"b": 1, "a": 2}) == '{"a":2,"b":1}'
    assert hash_json({"a": [1, 2]}).startswith("sha256:")
    assert sha256_text("x") == sha256_text("x")
