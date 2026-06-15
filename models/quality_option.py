from dataclasses import dataclass


@dataclass(slots=True)
class QualityOption:
    """
    Represents one downloadable video quality.
    """

    label: str

    format_selector: str

    height: int

    extension: str

    fps: int | None = None

    filesize: int | None = None

    video_codec: str | None = None