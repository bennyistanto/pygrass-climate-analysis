"""Checksums and git state for the manifest."""
from pathlib import Path

from pgca import provenance


def test_sha256_known_value(tmp_path):
    p = tmp_path / "abc.txt"
    p.write_bytes(b"abc")
    assert provenance.sha256(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    entry = provenance.file_entry(p, url="x")
    assert entry == {"file": "abc.txt", "bytes": 3, "sha256": provenance.sha256(p), "url": "x"}


def test_git_state_outside_a_repository(tmp_path):
    state = provenance.git_state(tmp_path)
    assert set(state) == {"commit", "uncommitted_changes"}


def test_git_state_of_this_repository():
    state = provenance.git_state(Path(__file__).resolve().parents[1])
    assert state["commit"] is None or len(state["commit"]) == 40
