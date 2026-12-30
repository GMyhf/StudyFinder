"""Build a small windowed launcher; Streamlit itself is NOT bundled."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    build = ROOT / "build/launcher"
    build.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
                    "--noupx", "--name", "StudyFinder", "--distpath", str(ROOT / "dist"),
                    "--workpath", str(build / "work"), "--specpath", str(build),
                    str(ROOT / "launcher.pyw")], cwd=ROOT, check=True)
    shutil.copy2(ROOT / "dist/StudyFinder.exe", ROOT / "StudyFinder.exe")
    (ROOT / "launcher-runtime.local.json").write_text(
        json.dumps({"python": sys.executable}, ensure_ascii=False), encoding="utf-8")
    print("Created", ROOT / "StudyFinder.exe")
    print("This launcher uses an external Python environment with requirements.txt installed.")


if __name__ == "__main__":
    main()
