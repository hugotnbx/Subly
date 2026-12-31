"""Loads the untouched original scripts so tests can run them as the reference."""
import builtins
import importlib.util
import os
import types
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "reference" / "original_scripts"


def load(name: str) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(f"original_{name}", SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.print = lambda *args, **kwargs: None
    return module


class FakeFFmpeg:
    """Deterministic stand-in: the output's content is made of its inputs."""

    def __init__(self, fail=lambda cmd: False):
        self.commands = []
        self.fail = fail

    def returncode(self, cmd) -> int:
        self.commands.append(list(cmd))
        inputs = [cmd[i + 1] for i, arg in enumerate(cmd) if arg == "-i"]
        if not all(os.path.exists(path) for path in inputs):
            return 1
        output = cmd[-1]
        if os.path.normcase(os.path.abspath(output)) in {
            os.path.normcase(os.path.abspath(path)) for path in inputs
        }:
            return 1
        if self.fail(cmd):
            return 1
        content = "|".join(Path(path).read_text(encoding="utf-8") for path in inputs)
        Path(output).write_text(f"MUX[{content}]", encoding="utf-8")
        return 0

    def as_subprocess(self):
        """Replacement for the ``subprocess`` module seen by an original script."""
        return types.SimpleNamespace(
            run=lambda cmd: types.SimpleNamespace(returncode=self.returncode(cmd))
        )


def run_mux_script(name: str, folder: Path, fake: FakeFFmpeg) -> None:
    module = load(name)
    module.subprocess = fake.as_subprocess()
    entry = module.process_video if name == "add_subtitles_movies" else module.process_videos
    entry(str(folder))


def run_sync_script(folder: Path, offset: str, fake: FakeFFmpeg, monkeypatch) -> int:
    """Run ``main()`` in ``folder`` and return its exit code."""
    module = load("fix_subtitles_time")
    module.subprocess = fake.as_subprocess()
    monkeypatch.chdir(folder)
    monkeypatch.setattr(builtins, "input", lambda _prompt: offset)
    try:
        module.main()
    except SystemExit as exc:
        return exc.code
    return 0


def snapshot(folder: Path) -> dict[str, str]:
    """Every path below ``folder`` with its content (``<dir>`` for folders)."""
    return {
        path.relative_to(folder).as_posix():
            "<dir>" if path.is_dir() else path.read_text(encoding="utf-8")
        for path in folder.rglob("*")
    }


def populate(folder: Path, names) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_text(f"content of {name}", encoding="utf-8")
