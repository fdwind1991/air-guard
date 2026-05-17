from air_guard.project.lockfile import build_lockfile, load_lockfile, write_lockfile


def test_lockfile_written_and_loaded(tmp_path):
    lock = build_lockfile("air/contracts.air", "sha256:s", "sha256:g", [{"name": "typescript", "out": "out", "files": []}])
    path = tmp_path / "air" / "air.lock"
    write_lockfile(path, lock)
    assert load_lockfile(path)["graph_hash"] == "sha256:g"
