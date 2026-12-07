from services.history_service import HistoryService


def test_add_entry_prepends(tmp_path, monkeypatch):
    root = tmp_path / "app"
    root.mkdir()
    monkeypatch.setattr("services.history_service.get_app_root", lambda: root)

    svc = HistoryService()
    svc.add_entry(title="A", url="u1", file_path="f1", size=10)
    svc.add_entry(title="B", url="u2", file_path="f2", size=20)

    history = svc.load_history()
    assert len(history) == 2
    assert history[0].title == "B"
    assert history[1].title == "A"
    assert history[0].file_size_bytes == 20


def test_load_empty_when_no_file(tmp_path, monkeypatch):
    root = tmp_path / "app"
    root.mkdir()
    monkeypatch.setattr("services.history_service.get_app_root", lambda: root)
    assert HistoryService().load_history() == []
