from matchday.extract import already_downloaded, match_ids


def test_match_ids_reads_every_match(tmp_path):
    path = tmp_path / "matches.json"
    path.write_text('[{"match_id": 10}, {"match_id": 11}]', encoding="utf-8")
    assert match_ids(path) == [10, 11]


def test_already_downloaded_rejects_missing_and_empty_files(tmp_path):
    empty = tmp_path / "empty.json"
    empty.write_text("", encoding="utf-8")
    present = tmp_path / "present.json"
    present.write_bytes(b"{}")

    assert not already_downloaded(tmp_path / "missing.json")
    assert not already_downloaded(empty)
    assert already_downloaded(present)
