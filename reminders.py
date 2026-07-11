"""
reminders.py
Background reminder checker. Polls the database periodically (via the
Tkinter event loop, using `after`) and pops up a notification when a
task's reminder window has arrived.
"""

from datetime import datetime, timedelta
from tkinter import messagebox

CHECK_INTERVAL_MS = 30_000  # check every 30 seconds


class ReminderService:
    def __init__(self, root, db):
        self.root = root
        self.db = db
        self.notified_ids = set()
        self._running = False

    def start(self):
        self._running = True
        self._check_loop()

    def stop(self):
        self._running = False

    def _check_loop(self):
        if not self._running:
            return
        self._check_due_reminders()
        self.root.after(CHECK_INTERVAL_MS, self._check_loop)

    def _check_due_reminders(self):
        now = datetime.now()
        tasks = self.db.get_all_tasks()
        for task in tasks:
            if task["status"] == "Completed":
                continue
            if task["id"] in self.notified_ids:
                continue
            reminder_minutes = task.get("reminder_minutes") or 0
            if reminder_minutes <= 0:
                continue
            if not task.get("due_time"):
                continue

            try:
                due_dt = datetime.strptime(
                    f"{task['due_date']} {task['due_time']}", "%Y-%m-%d %H:%M"
                )
            except ValueError:
                continue

            remind_at = due_dt - timedelta(minutes=reminder_minutes)

            if remind_at <= now <= due_dt:
                self.notified_ids.add(task["id"])
                messagebox.showinfo(
                    "Task Reminder",
                    f"\"{task['title']}\" is due at {task['due_time']} "
                    f"on {task['due_date']}.\nPriority: {task['priority']}"
                )