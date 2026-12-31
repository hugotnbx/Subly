from subly.core.ffmpeg import CancelToken, RunOutcome
from subly.core.workspace import Workspace, attach_imported_srts


class FakeRunner:
    """Plays the part of FFmpegRunner on top of the shared FakeFFmpeg."""

    executable = "ffmpeg"

    def __init__(self, fake):
        self.fake = fake
        self.cancel = CancelToken()

    def run(self, cmd):
        return RunOutcome(self.fake.returncode(cmd), "")


def folder_listings(folder, extensions=(".mp4", ".srt")):
    workspace = Workspace(extensions)
    workspace.add_folder(str(folder))
    return attach_imported_srts(workspace.listings())[0]


def relative(commands, folder):
    return [[arg.replace(str(folder), "<root>") for arg in cmd] for cmd in commands]
