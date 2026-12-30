"""Windows GUI launcher; business dependencies stay in the selected external Python."""
from __future__ import annotations

import argparse
import json
import os
import queue
import sys
import tempfile
import threading
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from core.launcher_service import LocalService, probe_runtime, runtime_candidates


def project_root():
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent


def self_check(project, python, report, data=None):
    result = {"ok": False}
    with tempfile.TemporaryDirectory(prefix="studyfinder-launcher-") as temporary:
        service = LocalService(project, data or temporary)
        try:
            result["runtime"] = probe_runtime(python, project)
            result["url"] = service.start(python, preferred_port=0)
            deadline = time.monotonic() + 40
            while time.monotonic() < deadline:
                if not service.running:
                    raise RuntimeError("服务提前退出，请查看启动日志。")
                if service.ready():
                    result["health"] = "HTTP 200 / ok"
                    result["ok"] = True
                    break
                time.sleep(0.15)
            else:
                raise TimeoutError("服务启动超时。")
        except Exception as exc:
            result["error"] = str(exc)
        finally:
            service.stop()
            result["child_stopped"] = not service.running
    Path(report).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if result["ok"] else 1


class Launcher:
    def __init__(self, window, project):
        self.window = window
        self.project = Path(project)
        self.service = LocalService(project)
        self.messages = queue.Queue()
        self.cancel = threading.Event()
        self.busy = False
        self.closing = False
        self.ready = False
        self.last_probe = ""
        candidates = runtime_candidates(project)
        self.python = tk.StringVar(value=candidates[0] if candidates else "")
        self.status = tk.StringVar(value="尚未启动")
        self.address = tk.StringVar(value="启动后显示本地地址")
        self.auto_open = tk.BooleanVar(value=True)
        window.title("StudyFinder")
        window.geometry("680x500")
        window.minsize(640, 500)
        window.configure(bg="#fbfbf8")
        style = ttk.Style(window)
        style.theme_use("clam")
        style.configure(".", font=("Microsoft YaHei UI", 10), background="#fbfbf8", foreground="#26352f")
        style.configure("Title.TLabel", font=("Segoe UI", 24, "bold"))
        style.configure("Muted.TLabel", foreground="#727970")
        style.configure("Status.TLabel", font=("Microsoft YaHei UI", 12, "bold"), foreground="#356653")
        style.configure("TButton", padding=(12, 8))
        style.configure("Primary.TButton", background="#356653", foreground="white")
        style.map("Primary.TButton", background=[("active", "#294f40"), ("disabled", "#a8b4a9")])
        body = ttk.Frame(window, padding=24)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="StudyFinder", style="Title.TLabel").pack(anchor="w")
        ttk.Label(body, text="个人资料库  /  本地服务启动器", style="Muted.TLabel").pack(anchor="w", pady=(2, 14))
        ttk.Label(body, textvariable=self.status, style="Status.TLabel").pack(anchor="w")
        self.url_entry = ttk.Entry(body, textvariable=self.address, state="readonly")
        self.url_entry.pack(fill="x", pady=(10, 14))
        row = ttk.Frame(body)
        row.pack(fill="x")
        self.start_button = ttk.Button(row, text="启动服务", style="Primary.TButton", command=self.start)
        self.start_button.pack(side="left")
        self.open_button = ttk.Button(row, text="打开界面", command=self.open_browser, state="disabled")
        self.open_button.pack(side="left", padx=10)
        self.stop_button = ttk.Button(row, text="停止服务", command=self.stop, state="disabled")
        self.stop_button.pack(side="left")
        ttk.Checkbutton(body, text="启动成功后自动打开浏览器", variable=self.auto_open).pack(anchor="w", pady=(8, 10))
        ttk.Separator(body).pack(fill="x", pady=(0, 10))
        ttk.Label(body, text="Python 环境").pack(anchor="w")
        row = ttk.Frame(body)
        row.pack(fill="x", pady=(6, 6))
        self.python_entry = ttk.Entry(row, textvariable=self.python)
        self.python_entry.pack(side="left", fill="x", expand=True)
        self.browse_button = ttk.Button(row, text="选择…", command=self.choose_python)
        self.browse_button.pack(side="left", padx=(8, 0))
        ttk.Label(body, text="首次在新电脑使用时，需在该环境安装 requirements.txt。",
                  style="Muted.TLabel").pack(anchor="w")
        footer = ttk.Frame(body)
        footer.pack(fill="x", pady=(10, 0))
        ttk.Button(footer, text="查看日志", command=self.show_log).pack(side="left")
        ttk.Button(footer, text="项目文件夹", command=lambda: os.startfile(str(self.project))).pack(side="left", padx=8)
        ttk.Label(body, text="正常关闭启动器时，会停止由它启动的服务；已保存的数据保留。",
                  style="Muted.TLabel").pack(anchor="w", pady=(8, 0))
        window.protocol("WM_DELETE_WINDOW", self.close)
        window.after(150, self.tick)

    def choose_python(self):
        value = filedialog.askopenfilename(title="选择 Python 解释器",
                                           filetypes=[("Python executable", "python.exe"), ("Executable", "*.exe")])
        if value:
            self.python.set(value)

    def open_browser(self):
        if self.ready and self.service.running:
            webbrowser.open(self.service.url)

    def show_log(self):
        if self.service.log_path.is_file():
            os.startfile(str(self.service.log_path))
        else:
            messagebox.showinfo("StudyFinder", "日志会在启动服务后生成。")

    def buttons(self):
        active = self.service.running
        self.start_button.configure(state="disabled" if self.busy or active or self.closing else "normal")
        self.stop_button.configure(state="normal" if active and not self.busy and not self.closing else "disabled")
        self.open_button.configure(state="normal" if active and self.ready and not self.closing else "disabled")
        editable = "disabled" if self.busy or active or self.closing else "normal"
        self.python_entry.configure(state=editable)
        self.browse_button.configure(state=editable)

    def start(self):
        if self.busy or self.service.running:
            return
        selected = self.python.get().strip().strip('"')
        self.busy = True
        self.ready = False
        self.cancel.clear()
        self.status.set("检查环境并启动…")
        self.buttons()

        def worker():
            try:
                runtime = probe_runtime(selected, self.project)
                if self.cancel.is_set():
                    return
                self.service.data.mkdir(parents=True, exist_ok=True)
                (self.service.data / "launcher.json").write_text(
                    json.dumps({"python": runtime["python"]}, ensure_ascii=False), encoding="utf-8")
                url = self.service.start(runtime["python"])
                self.messages.put(("address", url))
                deadline = time.monotonic() + 45
                while not self.cancel.is_set() and time.monotonic() < deadline:
                    if not self.service.running:
                        raise RuntimeError("服务启动失败或已退出。请查看日志。")
                    if self.service.ready():
                        self.messages.put(("ready", runtime["version"]))
                        return
                    time.sleep(0.15)
                self.service.stop()
                if not self.cancel.is_set():
                    raise TimeoutError("启动超时，已停止本次服务。请查看日志。")
            except Exception as exc:
                self.service.stop()
                self.messages.put(("error", str(exc)))
            finally:
                self.messages.put(("idle", None))

        threading.Thread(target=worker, daemon=True).start()

    def stop(self):
        if self.busy:
            return
        self.busy = True
        self.status.set("正在停止…")
        self.ready = False
        self.buttons()

        def worker():
            try:
                self.service.stop()
                self.messages.put(("stopped", None))
            except Exception as exc:
                self.messages.put(("error", str(exc)))
            finally:
                self.messages.put(("idle", None))
        threading.Thread(target=worker, daemon=True).start()

    def close(self):
        self.closing = True
        self.cancel.set()
        self.status.set("正在关闭…")
        self.buttons()

    def tick(self):
        try:
            while True:
                kind, value = self.messages.get_nowait()
                if kind == "address":
                    self.address.set(value)
                elif kind == "ready" and not self.closing:
                    self.ready = True
                    self.status.set(f"运行中  ·  Python {value}")
                    if self.auto_open.get():
                        self.open_browser()
                elif kind == "stopped":
                    self.status.set("已停止 · 数据已保留")
                    self.address.set("启动后显示本地地址")
                elif kind == "error" and not self.closing:
                    self.status.set("启动未完成")
                    messagebox.showerror("StudyFinder", value)
                elif kind == "idle":
                    self.busy = False
        except queue.Empty:
            pass
        if self.closing and not self.busy:
            if self.service.running:
                self.stop()
            else:
                self.service.stop()
                self.window.destroy()
                return
        elif self.ready and not self.service.running:
            self.ready = False
            self.status.set("服务已退出 · 可查看日志")
        self.buttons()
        self.window.after(150, self.tick)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--project", type=Path)
    parser.add_argument("--python", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    project = (args.project or project_root()).resolve()
    if args.self_check:
        candidates = runtime_candidates(project)
        python = args.python or (Path(candidates[0]) if candidates else None)
        if not python or not args.report:
            return 2
        return self_check(project, python, args.report, args.data)
    window = tk.Tk()
    Launcher(window, project)
    window.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
