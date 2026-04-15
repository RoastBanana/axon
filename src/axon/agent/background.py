import subprocess
import threading
import uuid


class BackgroundManager:
    def __init__(self, workdir: str):
        self.workdir = workdir
        self.tasks = {}
        self.notification_queue = []
        self.lock = threading.Lock()

    def run(self, command: str) -> str:
        task_id = str(uuid.uuid4())[:8]
        self.tasks[task_id] = {"status": "running", "result": None, "command": command}
        thread = threading.Thread(
            target=self._execute, args=(task_id, command), daemon=True
        )
        thread.start()
        return f"Background task {task_id} started: {command[:80]}"

    def _execute(self, task_id: str, command: str):
        try:
            r = subprocess.run(
                command,
                shell=True,
                cwd=self.workdir,
                capture_output=True,
                text=True,
                timeout=300,
            )
            output = (r.stdout + r.stderr).strip()[:50000]
            status = "completed"
        except subprocess.TimeoutExpired:
            output = "Error: Timeout (300s)"
            status = "timeout"
        except Exception as e:
            output = f"Error: {e}"
            status = "error"

        self.tasks[task_id]["status"] = status
        self.tasks[task_id]["result"] = output or "(no output)"
        with self.lock:
            self.notification_queue.append(
                {
                    "task_id": task_id,
                    "status": status,
                    "command": command[:80],
                    "result": (output or "(no output)")[:500],
                }
            )

    def run_callable(self, fn, args=(), kwargs=None, description: str = "") -> str:
        """Run any Python callable in a background thread."""
        task_id = str(uuid.uuid4())[:8]
        label = description or fn.__name__
        self.tasks[task_id] = {"status": "running", "result": None, "command": label}
        thread = threading.Thread(
            target=self._execute_callable,
            args=(task_id, fn, args, kwargs or {}, label),
            daemon=True,
        )
        thread.start()
        return f"Background task {task_id} started: {label}"

    def _execute_callable(self, task_id: str, fn, args, kwargs, label: str):
        try:
            output = str(fn(*args, **kwargs))[:50000]
            status = "completed"
        except Exception as e:
            output = f"Error: {e}"
            status = "error"

        self.tasks[task_id]["status"] = status
        self.tasks[task_id]["result"] = output or "(no output)"
        with self.lock:
            self.notification_queue.append(
                {
                    "task_id": task_id,
                    "status": status,
                    "command": label[:80],
                    "result": (output or "(no output)")[:500],
                }
            )

    def check(self, task_id: str = None) -> str:
        if task_id:
            t = self.tasks.get(task_id)
            if not t:
                return f"Error: Unknown task {task_id}"
            return (
                f"[{t['status']}] {t['command'][:60]}\n{t.get('result') or '(running)'}"
            )
        lines = [
            f"{tid}: [{t['status']}] {t['command'][:60]}"
            for tid, t in self.tasks.items()
        ]
        return "\n".join(lines) if lines else "No background tasks."

    def drain_notifications(self) -> list:
        with self.lock:
            notifs = list(self.notification_queue)
            self.notification_queue.clear()
        return notifs
