import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.launcher_service import LocalService, available_port, probe_runtime, runtime_candidates


class LauncherTests(unittest.TestCase):
    def test_occupied_port_selects_another(self):
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            port = busy.getsockname()[1]
            self.assertNotEqual(available_port(port), port)

    def test_missing_project_does_not_spawn(self):
        with tempfile.TemporaryDirectory() as td:
            service = LocalService(td)
            with patch("core.launcher_service.subprocess.Popen") as launch:
                with self.assertRaises(ValueError):
                    service.start(sys.executable)
                launch.assert_not_called()

    def test_stop_only_owns_its_child_and_waits(self):
        with tempfile.TemporaryDirectory() as td:
            service = LocalService(td)
            child = Mock()
            child.poll.return_value = None
            child.wait.side_effect = [subprocess.TimeoutExpired("test", 5), 0]
            service.process = child
            service.stop()
            child.terminate.assert_called_once()
            child.kill.assert_called_once()
            self.assertIsNone(service.process)
            service.stop()
            self.assertEqual(child.terminate.call_count, 1)

    def test_missing_python_is_clear_error(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                probe_runtime(Path(td) / "missing.exe", td)

    def test_start_preserves_data_path_and_safe_arguments(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project space"
            root.mkdir()
            (root / "app.py").write_text("", encoding="utf-8")
            data = Path(td) / "custom data"
            service = LocalService(root, data)
            child = Mock()
            child.poll.return_value = None
            with patch("core.launcher_service.subprocess.Popen", return_value=child) as launch, ExitStack() as cleanup:
                cleanup.callback(service.stop)
                url = service.start(sys.executable, 0)
                arguments = launch.call_args.args[0]
                options = launch.call_args.kwargs
                self.assertTrue(url.startswith("http://127.0.0.1:"))
                self.assertIsInstance(arguments, list)
                self.assertIn(str(root.resolve() / "app.py"), arguments)
                self.assertEqual(options["env"]["STUDYFINDER_DATA"], str(data.resolve()))
                self.assertIn("--server.headless", arguments)
                self.assertNotIn("shell", options)
                self.assertEqual(service.start(sys.executable), url)
                self.assertEqual(launch.call_count, 1)
                service.stop()

    def test_saved_runtime_candidate_and_deduplication(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "launcher-runtime.local.json").write_text(json.dumps({"python": sys.executable}), encoding="utf-8")
            candidates = runtime_candidates(root)
            self.assertIn(str(Path(sys.executable).resolve()), candidates)
            self.assertEqual(len(candidates), len(set(p.casefold() for p in candidates)))


if __name__ == "__main__":
    unittest.main()
