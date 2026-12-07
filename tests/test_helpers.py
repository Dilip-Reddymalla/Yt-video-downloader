from utils.helpers import seconds_to_time, theme_colors


def test_seconds_to_time_none():
    assert seconds_to_time(None) == "-"
    assert seconds_to_time(0) == "-"


def test_seconds_to_time_minutes():
    assert seconds_to_time(65) == "1:05"


def test_seconds_to_time_hours():
    assert seconds_to_time(3661) == "1:01:01"


def test_theme_colors_shape():
    colors = theme_colors()
    assert "bg" in colors and "fg" in colors
    assert isinstance(colors["bg"], str)
    assert isinstance(colors["fg"], str)
