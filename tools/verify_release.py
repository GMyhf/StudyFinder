"""Verify a copied source tree and the built EXE using temporary data only."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    report = {"checked_at": datetime.now(timezone.utc).isoformat(),
              "fresh_directory": True, "fresh_python_install": False}
    with tempfile.TemporaryDirectory(prefix="StudyFinder-release-check-") as temporary:
        project = Path(temporary) / "StudyFinder"
        project.mkdir()
        for name in ("app.py", "launcher.pyw", "StudyFinder.exe", "README.md", "requirements.txt",
                     "requirements-pdf.txt", "start.bat"):
            if (ROOT / name).is_file():
                shutil.copy2(ROOT / name, project / name)
        for name in ("core", "assets", "docs", "examples", "tests", ".streamlit"):
            shutil.copytree(ROOT / name, project / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "secrets.toml"))
        options = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
                                cwd=project, env=env, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=120, **options)
        report["test_ok"] = result.returncode == 0
        report["test_summary"] = result.stderr[-500:]
        if not report["test_ok"]:
            print(result.stderr)
        executable = project / "StudyFinder.exe"
        if executable.is_file():
            exe_report = Path(temporary) / "exe-report.json"
            command = [str(executable), "--self-check", "--project", str(project),
                       "--python", sys.executable, "--report", str(exe_report)]
            completed = subprocess.run(command, cwd=project, env=env, timeout=90, **options)
            report["exe_exit_code"] = completed.returncode
            report["exe_check"] = json.loads(exe_report.read_text(encoding="utf-8")) if exe_report.is_file() else {
                "ok": False, "error": "EXE did not produce its self-check report."}
        else:
            report["exe_check"] = {"ok": False, "error": "No built executable"}
    output = ROOT / "docs/release-check.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["test_ok"] and report["exe_check"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
