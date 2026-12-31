"""Tiny real videos for the interface tests."""
import subprocess

SRT = "1\n00:00:01,000 --> 00:00:02,000\nBonjour é\n"


def make_video(path, subtitles=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=d=4:s=96x54:r=10",
            "-f", "lavfi", "-i", "sine=d=4"]
    if subtitles:
        srt = path.with_suffix(".tmp-srt")
        srt.write_text(SRT, encoding="utf-8")
        args += ["-f", "srt", "-i", str(srt), "-c:s", "mov_text", "-metadata:s:s:0", "language=eng"]
    subprocess.run([*args, "-c:v", "libx264", "-c:a", "aac", str(path)], check=True,
                   stdin=subprocess.DEVNULL)
    if subtitles:
        srt.unlink()


def make_srt(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(SRT, encoding="utf-8")


def slow(run):
    """Wrap FFmpegRunner.run so that FFmpeg reads its input at 1x speed."""
    def wrapper(self, cmd):
        return run(self, [cmd[0], "-re", *cmd[1:]])
    return wrapper


def names(folder):
    return {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}
