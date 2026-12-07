from models import SettingsModel
from services.settings_service import SettingsService


def _make_service(tmp_path, monkeypatch):
    root = tmp_path / "app"
    root.mkdir()
    monkeypatch.setattr("services.settings_service.get_app_root", lambda: root)
    return SettingsService()


def test_default_settings_when_no_file(tmp_path, monkeypatch):
    svc = _make_service(tmp_path, monkeypatch)
    settings = svc.load_settings()
    assert isinstance(settings, SettingsModel)
    assert settings.theme_preference == "darkly"
    # Default download path should fall back to a real folder
    assert settings.last_download_path


def test_roundtrip_save_load(tmp_path, monkeypatch):
    svc = _make_service(tmp_path, monkeypatch)
    settings = SettingsModel(theme_preference="superhero", last_download_path=str(tmp_path))
    svc.save_settings(settings)

    loaded = svc.load_settings()
    assert loaded.theme_preference == "superhero"
    assert loaded.last_download_path == str(tmp_path)


def test_ignores_unknown_keys(tmp_path, monkeypatch):
    svc = _make_service(tmp_path, monkeypatch)
    # Write a settings file with junk keys
    import json
    (svc.config_dir / "settings.json").write_text(
        json.dumps({"last_download_path": str(tmp_path), "junk": 123}),
        encoding="utf-8",
    )
    loaded = svc.load_settings()
    assert loaded.theme_preference == "darkly"
    assert loaded.last_download_path == str(tmp_path)
