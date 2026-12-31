"""File types accepted by the pages."""

VIDEO_EXTENSIONS = (
    ".mp4", ".mkv", ".avi", ".mov", ".m4v", ".webm", ".wmv", ".flv", ".f4v", ".mpg", ".mpeg",
    ".mpe", ".m2v", ".ts", ".mts", ".m2ts", ".vob", ".ogv", ".3gp", ".3g2", ".asf", ".divx",
    ".mxf", ".rm", ".rmvb",
)
AUDIO_EXTENSIONS = (
    ".mp3", ".m4a", ".aac", ".ac3", ".eac3", ".dts", ".flac", ".wav", ".mka", ".ogg", ".opus",
    ".wma",
)
SUBTITLE_EXTENSION = ".srt"


def is_video(name: str) -> bool:
    return name.lower().endswith(VIDEO_EXTENSIONS)


def is_subtitle(name: str) -> bool:
    return name.lower().endswith(SUBTITLE_EXTENSION)
