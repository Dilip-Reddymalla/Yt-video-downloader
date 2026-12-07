from services.download_service import DownloadService


def test_cancel_flag_defaults_to_false():
    assert DownloadService().is_cancelled() is False


def test_cancel_flag_sets():
    svc = DownloadService()
    svc.cancel()
    assert svc.is_cancelled() is True


def test_cleanup_partial_files(tmp_path):
    svc = DownloadService()
    (tmp_path / "a.mp4.part").write_text("x")
    (tmp_path / "b.mp4").write_text("y")

    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "c.mp4.part").write_text("z")
    (sub / "keep.mp4").write_text("w")

    removed = svc.cleanup_partial_files(str(tmp_path))

    assert removed == 2
    assert not (tmp_path / "a.mp4.part").exists()
    assert (tmp_path / "b.mp4").exists()
    assert not (sub / "c.mp4.part").exists()
    assert (sub / "keep.mp4").exists()


def test_cleanup_ignores_missing_path():
    assert DownloadService().cleanup_partial_files("Z:/definitely/missing") == 0
