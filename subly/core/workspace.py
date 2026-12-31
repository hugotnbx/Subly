"""The files a page works on: whole folders, picked files, or both."""
from __future__ import annotations

import os
from collections.abc import Callable, Iterable

from .models import Ignored, Listing


class Workspace:
    """Keeps selected files and hands them to the plans in script order.

    The scripts read one folder with ``os.listdir``. A selection therefore
    becomes one listing per folder, always in ``os.listdir`` order, because the
    order decides which subtitle wins when several match.
    """

    def __init__(
        self, extensions: Iterable[str], belongs: Callable[[str], bool] = lambda _name: True,
    ) -> None:
        self.extensions = tuple(extensions)
        self.belongs = belongs  # tells movies from episodes, for example
        self._folders: dict[str, str] = {}  # normcased folder -> folder
        self._files: dict[str, set[str]] = {}  # normcased folder -> normcased names

    def __len__(self) -> int:
        return sum(len(names) for names in self._files.values())

    @property
    def folders(self) -> list[str]:
        return [self._folders[key] for key, names in self._files.items() if names]

    def has_accepted_type(self, path: str) -> bool:
        return path.lower().endswith(self.extensions)

    def accepts(self, path: str) -> bool:
        return self.has_accepted_type(path) and self.belongs(os.path.basename(path))

    def add_file(self, path: str) -> bool:
        path = os.path.abspath(path)
        if not self.accepts(path) or not os.path.isfile(path):
            return False
        folder, name = os.path.split(path)
        key = os.path.normcase(folder)
        self._folders.setdefault(key, folder)
        names = self._files.setdefault(key, set())
        before = len(names)
        names.add(os.path.normcase(name))
        return len(names) > before

    def add_folder(self, folder: str) -> int:
        """Add the files directly inside ``folder``; like the scripts, no recursion."""
        return sum(self.add_file(os.path.join(folder, name)) for name in os.listdir(folder))

    def remove(self, path: str) -> None:
        folder, name = os.path.split(os.path.abspath(path))
        self._files.get(os.path.normcase(folder), set()).discard(os.path.normcase(name))

    def clear(self) -> None:
        self._folders.clear()
        self._files.clear()

    def listings(self) -> list[Listing]:
        """One listing per folder. Files deleted in the meantime disappear."""
        result = []
        for key, names in self._files.items():
            if not names:
                continue
            folder = self._folders[key]
            try:
                present = os.listdir(folder)
            except OSError:
                continue
            kept = [name for name in present if os.path.normcase(name) in names]
            if kept:
                result.append(Listing(folder, kept))
        return result


def attach_imported_srts(listings: list[Listing]) -> tuple[list[Listing], list[Ignored]]:
    """Hand SRT files imported from a separate folder to the folder of the videos.

    With videos in several folders the right one cannot be known (two shows can
    both have an S01E01), so those SRT files are reported instead of guessed.
    """
    with_video = [item for item in listings if _has_video(item)]
    without = [item for item in listings if not _has_video(item)]
    loose = [os.path.join(item.folder, name) for item in without for name in item.names]
    if not loose or not with_video:
        return listings, []
    if len(with_video) == 1:
        target = with_video[0]
        return [Listing(target.folder, target.names, loose)], []
    reason = "Videos come from several folders. Put this file in the same folder as its video."
    return with_video, [Ignored(path, reason) for path in loose]


def _has_video(listing: Listing) -> bool:
    return any(not name.lower().endswith(".srt") for name in listing.names)
