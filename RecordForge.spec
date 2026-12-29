# PyInstaller spec for the RecordForge desktop app.
#   python -m PyInstaller RecordForge.spec --noconfirm
# Produces dist/RecordForge/ (a folder with RecordForge.exe in it).
#
# A folder, not one big .exe: a one-file build unpacks itself into a temp
# folder on every start, which security software tends to distrust. UPX
# compression is off for the same reason. The version details below show as
# the file's publisher, product and version in Windows.

import re
from pathlib import Path

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
    VarStruct, VSVersionInfo,
)

VERSION = re.search(r'__version__ = "([^"]+)"', Path("recordforge/__init__.py").read_text()).group(1)
NUMBERS = tuple(int(n) for n in (VERSION.split(".") + ["0"])[:4])

details = VSVersionInfo(
    ffi=FixedFileInfo(filevers=NUMBERS, prodvers=NUMBERS),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "Michael Nocito"),
            StringStruct("FileDescription", "RecordForge"),
            StringStruct("FileVersion", VERSION),
            StringStruct("InternalName", "RecordForge"),
            StringStruct("LegalCopyright", "Copyright (c) Michael Nocito. MIT License."),
            StringStruct("OriginalFilename", "RecordForge.exe"),
            StringStruct("ProductName", "RecordForge"),
            StringStruct("ProductVersion", VERSION),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)

a = Analysis(
    ["recordforge/__main__.py"],
    datas=[
        ("recordforge/ui/ui.html", "recordforge/ui"),
        ("recordforge/renderers/templates", "recordforge/renderers/templates"),
    ],
    # pyarrow is a command-line extra; tkinter and the rest are never used.
    excludes=["pyarrow", "pandas", "numpy", "pytest", "tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name="RecordForge",
    console=False, upx=False, version=details,
)
coll = COLLECT(exe, a.binaries, a.datas, name="RecordForge", upx=False)
