# PyInstaller spec. Build from the project root:  pyinstaller packaging/rdr2-gallery.spec
from pathlib import Path

root = Path(SPECPATH).parent

a = Analysis(
    [str(root / "packaging" / "run_gallery.py")],
    pathex=[str(root)],
    datas=[(str(root / "rdr2gallery" / "templates"), "rdr2gallery/templates")],
    hiddenimports=[],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="RDR2-Gallery",
    console=True,   # keeps a small window open: shows the address and lets you stop the app
    upx=False,
)
