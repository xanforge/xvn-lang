# PyInstaller spec: native single-file `xvn` binary (no Python needed).
# Build:  pip install pyinstaller && pyinstaller xvn.spec
# Output: dist/xvn  (dist/xvn.exe on Windows)
import os

ROOT = os.path.abspath(os.getcwd())

a = Analysis(
    [os.path.join(ROOT, "tools", "xvn_entry.py")],
    pathex=[ROOT],
    binaries=[],
    datas=[(os.path.join(ROOT, "xvn_lang", "lib"), os.path.join("xvn_lang", "lib"))],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "test", "unittest"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="xvn",
    debug=False,
    strip=False,
    upx=False,
    console=True,
)
