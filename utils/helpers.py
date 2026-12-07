
def seconds_to_time(seconds):
    if not seconds:
        return "-"

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours:
        return f"{hours}:{minutes:02}:{secs:02}"

    return f"{minutes}:{secs:02}"


def theme_colors():
    """
    Return the active ttkbootstrap theme's background/foreground colors.

    Raw tkinter widgets (Canvas, Text) do not inherit a theme automatically,
    so they must be colored explicitly to match a dark/light window.
    """
    try:
        import ttkbootstrap as tb

        style = tb.Style()
        return {
            "bg": style.lookup("TFrame", "background"),
            "fg": style.lookup("TLabel", "foreground"),
        }
    except Exception:
        return {"bg": "#000000", "fg": "#ffffff"}
