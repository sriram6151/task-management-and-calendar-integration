"""
task_dialog.py
A modal Toplevel dialog used for both adding a new task and editing
an existing one. Performs basic input validation before returning
data to the caller via the `result` attribute.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

PRIORITIES = ["High", "Medium", "Low"]
REMINDER_OPTIONS = {
    "No reminder": 0,
    "5 minutes before": 5,
    "10 minutes before": 10,
    "15 minutes before": 15,
    "30 minutes before": 30,
    "1 hour before": 60,
    "1 day before": 1440,
}
REMINDER_LABELS_BY_VALUE = {v: k for k, v in REMINDER_OPTIONS.items()}


class TaskDialog(tk.Toplevel):
    def __init__(self, master, default_date=None, task=None, category_options=None):
        """
        default_date: 'YYYY-MM-DD' string used to prefill the due date for new tasks.
        task: dict of existing task data if editing, otherwise None (adding).
        category_options: iterable of existing category names to offer in the dropdown.
        """
        super().__init__(master)
        self.result = None
        self.task = task

        self.title("Edit Task" if task else "Add Task")
        self.resizable(False, False)
        self.configure(bg="#ffffff")
        self.transient(master)
        self.grab_set()

        default_date = default_date or datetime.now().strftime("%Y-%m-%d")

        pad = {"padx": 12, "pady": 6}

        form = tk.Frame(self, bg="#ffffff")
        form.pack(fill="both", expand=True, padx=10, pady=10)

        # Title
        tk.Label(form, text="Title *", bg="#ffffff", anchor="w").grid(row=0, column=0, sticky="w", **pad)
        self.title_entry = tk.Entry(form, width=38)
        self.title_entry.grid(row=0, column=1, columnspan=2, sticky="we", **pad)

        # Description
        tk.Label(form, text="Description", bg="#ffffff", anchor="w").grid(row=1, column=0, sticky="nw", **pad)
        self.desc_text = tk.Text(form, width=29, height=4)
        self.desc_text.grid(row=1, column=1, columnspan=2, sticky="we", **pad)

        # Due date
        tk.Label(form, text="Due Date * (YYYY-MM-DD)", bg="#ffffff", anchor="w").grid(row=2, column=0, sticky="w", **pad)
        self.date_entry = tk.Entry(form, width=15)
        self.date_entry.grid(row=2, column=1, sticky="w", **pad)
        self.date_entry.insert(0, default_date)

        # Due time
        tk.Label(form, text="Time (HH:MM, optional)", bg="#ffffff", anchor="w").grid(row=3, column=0, sticky="w", **pad)
        self.time_entry = tk.Entry(form, width=15)
        self.time_entry.grid(row=3, column=1, sticky="w", **pad)

        # Priority
        tk.Label(form, text="Priority", bg="#ffffff", anchor="w").grid(row=4, column=0, sticky="w", **pad)
        self.priority_var = tk.StringVar(value="Medium")
        priority_combo = ttk.Combobox(form, textvariable=self.priority_var, values=PRIORITIES,
                                       state="readonly", width=13)
        priority_combo.grid(row=4, column=1, sticky="w", **pad)

        # Category
        tk.Label(form, text="Category", bg="#ffffff", anchor="w").grid(row=5, column=0, sticky="w", **pad)
        existing_categories = sorted(set(["General", "Work", "Personal", "Study", "Health"]) | set(category_options or []))
        self.category_var = tk.StringVar(value="General")
        category_combo = ttk.Combobox(form, textvariable=self.category_var, values=existing_categories, width=20)
        category_combo.grid(row=5, column=1, columnspan=2, sticky="w", **pad)

        # Reminder
        tk.Label(form, text="Reminder", bg="#ffffff", anchor="w").grid(row=6, column=0, sticky="w", **pad)
        self.reminder_var = tk.StringVar(value="No reminder")
        reminder_combo = ttk.Combobox(form, textvariable=self.reminder_var,
                                       values=list(REMINDER_OPTIONS.keys()),
                                       state="readonly", width=20)
        reminder_combo.grid(row=6, column=1, columnspan=2, sticky="w", **pad)

        # Buttons
        btn_frame = tk.Frame(self, bg="#ffffff")
        btn_frame.pack(fill="x", pady=(0, 10), padx=10)

        save_btn = tk.Button(btn_frame, text="Save", width=10, bg="#3b6fd1", fg="white",
                              relief="flat", cursor="hand2", command=self._on_save)
        save_btn.pack(side="right", padx=4)

        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, relief="flat",
                                cursor="hand2", command=self.destroy)
        cancel_btn.pack(side="right", padx=4)

        if task:
            self._prefill(task)

        self.title_entry.focus_set()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_window(self)

    def _prefill(self, task):
        self.title_entry.insert(0, task.get("title", ""))
        self.desc_text.insert("1.0", task.get("description") or "")
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, task.get("due_date", ""))
        self.time_entry.insert(0, task.get("due_time") or "")
        self.priority_var.set(task.get("priority", "Medium"))
        self.category_var.set(task.get("category") or "General")
        reminder_val = task.get("reminder_minutes", 0) or 0
        self.reminder_var.set(REMINDER_LABELS_BY_VALUE.get(reminder_val, "No reminder"))

    def _on_save(self):
        title = self.title_entry.get().strip()
        description = self.desc_text.get("1.0", tk.END).strip()
        due_date = self.date_entry.get().strip()
        due_time = self.time_entry.get().strip()
        priority = self.priority_var.get()
        category = self.category_var.get().strip() or "General"
        reminder_minutes = REMINDER_OPTIONS.get(self.reminder_var.get(), 0)

        if not title:
            messagebox.showerror("Validation Error", "Title is required.", parent=self)
            return

        try:
            datetime.strptime(due_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Validation Error", "Due Date must be in YYYY-MM-DD format.", parent=self)
            return

        if due_time:
            try:
                datetime.strptime(due_time, "%H:%M")
            except ValueError:
                messagebox.showerror("Validation Error", "Time must be in HH:MM (24-hour) format.", parent=self)
                return

        self.result = {
            "title": title,
            "description": description,
            "due_date": due_date,
            "due_time": due_time,
            "priority": priority,
            "category": category,
            "reminder_minutes": reminder_minutes,
        }
        self.destroy()