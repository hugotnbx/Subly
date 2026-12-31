# PyInstaller recipe, run by tools/build.py.
import re
from pathlib import Path

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

ROOT = Path(SPECPATH)
VERSION = re.search(r'__version__ = "(.+)"', (ROOT / "subly/__init__.py").read_text()).group(1)
NUMBERS = tuple(map(int, VERSION.split("."))) + (0,)
ICON = str(ROOT / "assets/Subly_icon.ico")

# Qt parts that Subly never loads.
UNUSED = re.compile(
    r"PySide6[\\/](translations|opengl32sw\.dll"
    r"|qml[\\/](QtTest|QtNetwork"
    r"|QtQuick[\\/](LocalStorage|NativeStyle|Particles|Pdf|Scene2D|Scene3D|Timeline|VectorImage"
    r"|VirtualKeyboard|tooling|Controls[\\/](Fusion|Imagine|Material|Universal|FluentWinUI3"
    r"|Windows|designer)))"
    r"|Qt6(Pdf|VirtualKeyboard\w*|Test|QuickTest|QuickParticles|QuickTimeline\w*|QuickVectorImage\w*"
    r"|QuickNativeStyle|QuickWidgets|QuickControls2(Fusion|Imagine|Material|Universal|FluentWinUI3"
    r"|Windows|Native)\w*)\.dll"
    r"|plugins[\\/](imageformats[\\/]qpdf|platforminputcontexts|qmltooling))",
    re.IGNORECASE,
)

analysis = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=[
        (str(ROOT / "assets"), "assets"),
        (str(ROOT / "subly/ui/qml"), "subly/ui/qml"),
    ],
    excludes=["tkinter", "PySide6.QtWidgets", "PySide6.QtTest", "pytest"],
)
analysis.binaries = [item for item in analysis.binaries if not UNUSED.search(item[0])]
analysis.datas = [item for item in analysis.datas if not UNUSED.search(item[0])]

version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=NUMBERS, prodvers=NUMBERS),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("FileDescription", "Subly"),
            StringStruct("ProductName", "Subly"),
            StringStruct("FileVersion", VERSION),
            StringStruct("ProductVersion", VERSION),
            StringStruct("OriginalFilename", "Subly.exe"),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)

exe = EXE(
    PYZ(analysis.pure), analysis.scripts, exclude_binaries=True,
    name="Subly", icon=ICON, version=version_info, console=False, upx=False,
)
COLLECT(exe, analysis.binaries, analysis.datas, name="Subly", upx=False)
