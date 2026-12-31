"""Create a review archive using an explicit allowlist."""
import zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
FILES = ("app.py", "launcher.pyw", "StudyFinder.exe", "README.md", ".gitignore", "requirements.txt", "requirements-pdf.txt", "requirements-report.txt", "start.bat", ".streamlit/config.toml")
DIRECTORIES = ("assets", "core", "docs", "examples", "tests", "tools")
def create_archive():
    output = ROOT / "release/StudyFinder-review.zip"
    output.parent.mkdir(exist_ok=True)
    paths = [ROOT / p for p in FILES if (ROOT / p).is_file()]
    for name in DIRECTORIES:
        paths += [p for p in (ROOT / name).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"]
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(paths):
            archive.write(path, Path("StudyFinder") / path.relative_to(ROOT))
    print(output)
    print("Project review archive. Fill name and faculty, review the report, and rebuild the PDF before course submission.")
if __name__ == "__main__":
    create_archive()
