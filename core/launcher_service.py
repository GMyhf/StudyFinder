"""Launch and manage only the local Streamlit child owned by this launcher."""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener


def external_environment():
    """Avoid leaking the frozen launcher's Python/DLL locations into external Python."""
    env = os.environ.copy()
    env.pop("PYTHONHOME", None)
    env.pop("PYTHONPATH", None)
    if getattr(sys, "frozen", False):
        bundle = str(getattr(sys, "_MEIPASS", ""))
        if bundle:
            env["PATH"] = os.pathsep.join(
                p for p in env.get("PATH", "").split(os.pathsep)
                if not p.casefold().startswith(bundle.casefold()))
        if sys.platform == "win32":
            # Documented PyInstaller workaround for external programs on Windows.
            ctypes.windll.kernel32.SetDllDirectoryW(None)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def hidden_process_options():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}


def runtime_candidates(project):
    project = Path(project)
    candidates = [project / ".venv/Scripts/python.exe", project / ".venv/bin/python"]
    for config in (project / "data/launcher.json", project / "launcher-runtime.local.json"):
        try:
            candidates.append(Path(json.loads(config.read_text(encoding="utf-8"))["python"]))
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if not getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).with_name("python.exe") if sys.platform == "win32"
                          else Path(sys.executable))
    for key in ("VIRTUAL_ENV", "CONDA_PREFIX"):
        if os.environ.get(key):
            candidates.append(Path(os.environ[key]) / ("python.exe" if sys.platform == "win32" else "bin/python"))
    found = shutil.which("python.exe" if sys.platform == "win32" else "python3")
    if found:
        candidates.append(Path(found))
    unique = {}
    for candidate in candidates:
        if candidate.is_file() and "windowsapps" not in str(candidate).casefold():
            unique.setdefault(str(candidate.resolve()).casefold(), str(candidate.resolve()))
    return list(unique.values())


def probe_runtime(python, project):
    python = Path(python).expanduser()
    if not python.is_file():
        raise ValueError("请选择已安装 Python 环境中的 python.exe；也可以选项目 .venv 中的解释器。")
    script = (
        "import json,sys,streamlit,pandas;"
        "print(json.dumps({'python':sys.executable,'version':sys.version.split()[0],"
        "'streamlit':streamlit.__version__,'pandas':pandas.__version__}))"
    )
    result = subprocess.run([str(python), "-B", "-c", script], cwd=project,
                            env=external_environment(), capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=25, **hidden_process_options())
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[-1500:]
        raise ValueError("这个 Python 环境无法加载依赖。请按 README 安装 requirements.txt，"
                         "或选择已有依赖的环境。\n\n" + detail)
    try:
        return json.loads(result.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as exc:
        raise ValueError("无法确认 Python 环境，请重新选择解释器。") from exc


def available_port(preferred=8501):
    """Use the preferred loopback port when free, otherwise ask the OS for a free port."""
    for requested in (preferred, 0):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as handle:
                if sys.platform == "win32":
                    handle.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                handle.bind(("127.0.0.1", requested))
                return handle.getsockname()[1]
        except OSError:
            pass
    raise OSError("无法分配本地端口，请稍后重试。")


class LocalService:
    def __init__(self, project, data=None):
        self.project = Path(project).resolve()
        self.data = Path(data or os.environ.get("STUDYFINDER_DATA") or self.project / "data").resolve()
        self.log_path = self.data / "launcher.log"
        self.process = None
        self._log = None
        self.url = ""
        self.http = build_opener(ProxyHandler({}))

    @property
    def running(self):
        return self.process is not None and self.process.poll() is None

    def start(self, python, preferred_port=8501):
        if self.running:
            return self.url
        self.stop()
        if not (self.project / "app.py").is_file():
            raise ValueError("找不到 app.py。请把启动器与 app.py、core、assets、docs 放在同一项目目录。")
        port = available_port(preferred_port)
        self.data.mkdir(parents=True, exist_ok=True)
        self._log = self.log_path.open("a", encoding="utf-8", buffering=1)
        self._log.write(f"\n--- Starting StudyFinder on 127.0.0.1:{port} ---\n")
        env = external_environment()
        env["STUDYFINDER_DATA"] = str(self.data)
        command = [str(python), "-B", "-m", "streamlit", "run", str(self.project / "app.py"),
                   "--server.address", "127.0.0.1", "--server.port", str(port),
                   "--server.headless", "true", "--server.showEmailPrompt", "false",
                   "--browser.gatherUsageStats", "false"]
        try:
            self.process = subprocess.Popen(command, cwd=self.project, env=env, stdin=subprocess.DEVNULL,
                                            stdout=self._log, stderr=subprocess.STDOUT,
                                            **hidden_process_options())
        except BaseException:
            self._log.close()
            self._log = None
            raise
        self.url = f"http://127.0.0.1:{port}"
        return self.url

    def ready(self):
        if not self.running or not self.url:
            return False
        try:
            with self.http.open(self.url + "/_stcore/health", timeout=0.8) as response:
                return response.status == 200 and response.read(20).strip() == b"ok" and self.running
        except (URLError, OSError, TimeoutError):
            return False

    def stop(self):
        """Never enumerate/terminate unrelated processes or other manually started servers."""
        if self.running:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=3)
        self.process = None
        if self._log:
            self._log.close()
            self._log = None
