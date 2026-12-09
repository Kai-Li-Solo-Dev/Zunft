import json

import pytest

from subtracker.models import ValidationError
from subtracker.store import JsonStore, NotFoundError, StoreError

NEW = {"name": "Netflix", "amount": "15.49", "cycle": "monthly", "next_due": "2026-01-15"}


def test_add_persists_and_reloads(tmp_path):
    path = tmp_path / "data.json"
    store = JsonStore(path)
    s = store.add(NEW)
    assert s.id
    raw = json.loads(path.read_text())
    assert raw["version"] == 1
    assert raw["subscriptions"][0]["amount"] == "15.49"
    assert JsonStore(path).get(s.id) == s


def test_missing_file_is_empty(tmp_path):
    assert JsonStore(tmp_path / "nope.json").list() == []


def test_invalid_add_does_not_write(tmp_path):
    path = tmp_path / "data.json"
    store = JsonStore(path)
    with pytest.raises(ValidationError):
        store.add({**NEW, "amount": "-5"})
    assert not path.exists()


def test_duplicate_id_rejected(tmp_path):
    store = JsonStore(tmp_path / "d.json")
    store.add({**NEW, "id": "x"})
    with pytest.raises(ValidationError):
        store.add({**NEW, "id": "x"})


def test_update_partial_and_revalidates(tmp_path):
    store = JsonStore(tmp_path / "d.json")
    s = store.add(NEW)
    updated = store.update(s.id, {"active": False, "category": "Video"})
    assert updated.active is False and updated.category == "video"
    assert updated.amount == s.amount
    with pytest.raises(ValidationError):
        store.update(s.id, {"cycle": "daily"})
    with pytest.raises(ValidationError):
        store.update(s.id, {"id": "other"})
    assert store.get(s.id) == updated


def test_delete_and_not_found(tmp_path):
    store = JsonStore(tmp_path / "d.json")
    s = store.add(NEW)
    store.delete(s.id)
    with pytest.raises(NotFoundError):
        store.get(s.id)
    with pytest.raises(NotFoundError):
        store.delete(s.id)


@pytest.mark.parametrize("content", ["{not json", '{"subscriptions": [{"id": "x"}]}', "[]"])
def test_corrupt_file_raises(tmp_path, content):
    path = tmp_path / "d.json"
    path.write_text(content)
    with pytest.raises(StoreError):
        JsonStore(path)
    assert path.read_text() == content  # untouched


def test_no_temp_files_left(tmp_path):
    store = JsonStore(tmp_path / "d.json")
    store.add(NEW)
    assert [p.name for p in tmp_path.iterdir()] == ["d.json"]
