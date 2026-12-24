# PyInstaller recipe:  pyinstaller desktop/datafactory.spec
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata

ROOT = Path(SPECPATH).parent
datas = [(str(ROOT / name), name) for name in ("blueprints", "templates", "static", "migrations")]
binaries, hidden = [], ["blueprints.api.pages", "blueprints.core.pages", "blueprints.datasets.pages", "blueprints.auth.pages", "logging.config"]
for package in ("application", "models", "warehouse", "blueprints", "alembic", "flask_migrate", "limits", "flask_limiter", "cachelib", "flask_caching"):
    hidden += collect_submodules(package) if package != "alembic" else ["alembic.config", "alembic.runtime.migration"]
datas += copy_metadata("limits") + copy_metadata("Flask-Limiter")
extra, more, names = collect_all("alembic")
datas, binaries, hidden = datas + extra, binaries + more, hidden + names

analysis = Analysis([str(ROOT / "desktop" / "datafactory.py")], pathex=[str(ROOT)], datas=datas, binaries=binaries, hiddenimports=hidden,
                    excludes=["tkinter", "pytest", "numpy", "pandas"])
icon = str(ROOT / "desktop" / ("datafactory.icns" if sys.platform == "darwin" else "datafactory.ico"))
exe = EXE(PYZ(analysis.pure), analysis.scripts, exclude_binaries=True, name="DataFactory", console=False, icon=icon)
files = COLLECT(exe, analysis.binaries, analysis.datas, name="DataFactory")
if sys.platform == "darwin":
    app = BUNDLE(files, name="DataFactory.app", icon=icon, bundle_identifier="com.cleersoftware.datafactory",
                 info_plist={"CFBundleDisplayName": "Data factory", "NSHighResolutionCapable": True})
