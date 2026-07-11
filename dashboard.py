"""
dashboard.py
A simple statistics window for the task manager application.
"""

import tkinter as tk
from tkinter import ttk


class DashboardWindow(tk.Toplevel):
    def __init__(self, master, db, colors):
        super().__init__(master)
        self.title("Task Statistics")
        self.geometry("520x380")
        self.resizable(False, False)
        self.configure(bg=colors["app_bg"])

        stats = db.get_stats()
        upcoming = db.get_upcoming_tasks(limit=8)

        header = tk.Label(self, text="Task Dashboard", font=("Segoe UI", 14, "bold"),
                          bg=colors["app_bg"], fg=colors["text"])
        header.pack(pady=(16, 10))

        frame = tk.Frame(self, bg=colors["panel_bg"], bd=1, relief="solid")
        frame.pack(fill="both", expand=True, padx=16, pady=8)

        self._make_stat_row(frame, "Total Tasks", stats["total"], 0, colors)
        self._make_stat_row(frame, "Completed", stats["completed"], 1, colors)
        self._make_stat_row(frame, "Pending", stats["pending"], 2, colors)
        self._make_stat_row(frame, "Overdue", stats["overdue"], 3, colors)

        self._make_section_label(frame, "By Priority", 4, colors)
        self._make_key_value(frame, "High", stats["by_priority"].get("High", 0), 5, colors)
        self._make_key_value(frame, "Medium", stats["by_priority"].get("Medium", 0), 6, colors)
        self._make_key_value(frame, "Low", stats["by_priority"].get("Low", 0), 7, colors)

        self._make_section_label(frame, "Upcoming Tasks", 8, colors)
        self._make_upcoming_list(frame, upcoming, 9, colors)

    def _make_stat_row(self, parent, label, value, row, colors):
        tk.Label(parent, text=f"{label}", anchor="w", bg=colors["panel_bg"],
                 fg=colors["text"], font=("Segoe UI", 10)).grid(row=row, column=0, sticky="w",
                                                                     padx=12, pady=4)
        tk.Label(parent, text=str(value), anchor="e", bg=colors["panel_bg"],
                 fg=colors["text"], font=("Segoe UI", 10, "bold")).grid(row=row, column=1, sticky="e",
                                                                                padx=12, pady=4)

    def _make_section_label(self, parent, text, row, colors):
        tk.Label(parent, text=text, anchor="w", bg=colors["panel_bg"],
                 fg=colors["accent"], font=("Segoe UI", 10, "bold")).grid(row=row, column=0,
                                                                              columnspan=2, sticky="w",
                                                                              padx=12, pady=(12, 4))

    def _make_key_value(self, parent, key, value, row, colors):
        tk.Label(parent, text=f"  {key}", anchor="w", bg=colors["panel_bg"],
                 fg=colors["text"], font=("Segoe UI", 9)).grid(row=row, column=0, sticky="w",
                                                                     padx=20, pady=2)
        tk.Label(parent, text=str(value), anchor="e", bg=colors["panel_bg"],
                 fg=colors["text"], font=("Segoe UI", 9)).grid(row=row, column=1, sticky="e",
                                                                 padx=12, pady=2)

    def _make_upcoming_list(self, parent, tasks, row, colors):
        frame = tk.Frame(parent, bg=colors["panel_bg"])
        frame.grid(row=row, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 12))

        if not tasks:
            tk.Label(frame, text="No upcoming tasks.", bg=colors["panel_bg"], fg=colors["muted_text"],
                     font=("Segoe UI", 9, "italic")).pack(anchor="w", pady=4)
            return

        for task in tasks:
            label = f"{task['due_date']} {task['due_time'] or '--'}: {task['title']}"
            tk.Label(frame, text=label, anchor="w", bg=colors["panel_bg"], fg=colors["text"],
                     font=("Segoe UI", 9)).pack(anchor="w", pady=2)
