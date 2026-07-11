"""
app.py
Main application window. Combines the calendar widget, a task list
(Treeview), search/filter controls, and toolbar actions (Add / Edit /
Delete / Mark Complete / Export / Dashboard / Dark Mode) into one
cohesive Tkinter interface.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime

from db.database import Database
from gui.calendar_frame import CalendarFrame
from gui.task_dialog import TaskDialog
from gui.dashboard import DashboardWindow
from utils.reminders import ReminderService
from utils.export import export_tasks_to_csv
from utils.theme import ThemeManager

PRIORITY_COLORS = {
    "High": "#e05555",
    "Medium": "#e0a83f",
    "Low": "#3fa15a",
}


class TaskManagerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Task Management with Calendar Integration")
        self.geometry("1060x640")
        self.minsize(920, 560)

        self.db = Database()
        self.view_mode = tk.StringVar(value="date")  # "date" or "all"
        self.search_var = tk.StringVar(value="")
        self.category_filter_var = tk.StringVar(value="All")
        self.priority_filter_var = tk.StringVar(value="All")
        self.status_filter_var = tk.StringVar(value="All")

        self.theme = ThemeManager(mode="light")
        self._themed_widgets = []  # (widget, {option: color_key}) pairs for toggling

        self._build_layout()
        self._refresh_task_list()

        self.reminder_service = ReminderService(self, self.db)
        self.reminder_service.start()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- Theming helpers ----------

    def _themed(self, widget, **option_to_color_key):
        """Register a widget so its options get re-applied on theme toggle."""
        self._themed_widgets.append((widget, option_to_color_key))
        return widget

    def _apply_theme(self, colors=None):
        colors = colors or self.theme.colors
        self.configure(bg=colors["app_bg"])
        for widget, mapping in self._themed_widgets:
            try:
                opts = {opt: colors[key] for opt, key in mapping.items()}
                widget.configure(**opts)
            except tk.TclError:
                continue
        self._style_treeview(colors)
        self.calendar_frame.apply_theme(colors)

    def _style_treeview(self, colors):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", background=colors["panel_bg"], fieldbackground=colors["panel_bg"],
                         foreground=colors["text"], rowheight=24, borderwidth=0)
        style.configure("Treeview.Heading", background=colors["btn_bg"], foreground=colors["text"],
                         relief="flat")
        style.map("Treeview", background=[("selected", colors["selected_bg"])],
                   foreground=[("selected", colors["selected_fg"])])

    def _toggle_theme(self):
        self.theme.toggle()
        self._apply_theme()
        self._refresh_task_list()

    # ---------- Layout ----------

    def _build_layout(self):
        c = self.theme.colors
        self._build_toolbar()
        self._build_filter_bar()

        body = tk.Frame(self, bg=c["app_bg"])
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self._themed(body, bg="app_bg")

        # Left: calendar
        left_panel = tk.Frame(body, bg=c["panel_bg"], bd=1, relief="solid")
        left_panel.pack(side="left", fill="y", padx=(0, 12), pady=4)
        self._themed(left_panel, bg="panel_bg")

        self.calendar_frame = CalendarFrame(
            left_panel,
            on_date_select=self._on_date_selected,
            get_marked_days=self._get_marked_days,
            colors=c,
        )
        self.calendar_frame.pack(padx=10, pady=10)

        # Right: task list
        right_panel = tk.Frame(body, bg=c["panel_bg"], bd=1, relief="solid")
        right_panel.pack(side="left", fill="both", expand=True, pady=4)
        self._themed(right_panel, bg="panel_bg")

        list_header = tk.Frame(right_panel, bg=c["panel_bg"])
        list_header.pack(fill="x", padx=12, pady=(12, 4))
        self._themed(list_header, bg="panel_bg")

        self.list_title = tk.Label(list_header, text="Tasks", font=("Segoe UI", 13, "bold"),
                                    bg=c["panel_bg"], fg=c["text"])
        self.list_title.pack(side="left")
        self._themed(self.list_title, bg="panel_bg", fg="text")

        view_toggle = tk.Frame(list_header, bg=c["panel_bg"])
        view_toggle.pack(side="right")
        self._themed(view_toggle, bg="panel_bg")
        for label, value in [("Selected Day", "date"), ("All Tasks", "all")]:
            rb = tk.Radiobutton(view_toggle, text=label, variable=self.view_mode, value=value,
                                 bg=c["panel_bg"], fg=c["text"], selectcolor=c["panel_bg"],
                                 activebackground=c["panel_bg"], command=self._refresh_task_list)
            rb.pack(side="left")
            self._themed(rb, bg="panel_bg", fg="text", selectcolor="panel_bg", activebackground="panel_bg")

        columns = ("title", "date", "time", "priority", "category", "status")
        self.tree = ttk.Treeview(right_panel, columns=columns, show="headings", selectmode="browse")
        headings = {"title": "Title", "date": "Due Date", "time": "Time",
                    "priority": "Priority", "category": "Category", "status": "Status"}
        widths = {"title": 220, "date": 95, "time": 65, "priority": 80, "category": 100, "status": 95}
        for key, text in headings.items():
            self.tree.heading(key, text=text)
            self.tree.column(key, width=widths[key], anchor="center" if key != "title" else "w")
        self.tree.pack(fill="both", expand=True, padx=12, pady=8)
        self.tree.bind("<Double-1>", lambda e: self._edit_selected_task())

        for tag, color in PRIORITY_COLORS.items():
            self.tree.tag_configure(tag, foreground=color)
        self.tree.tag_configure("completed", foreground=c["muted_text"])

        action_bar = tk.Frame(right_panel, bg=c["panel_bg"])
        action_bar.pack(fill="x", padx=12, pady=(0, 12))
        self._themed(action_bar, bg="panel_bg")

        add_btn = self._make_button(action_bar, "+ Add Task", self._add_task, "accent", "accent_fg")
        add_btn.pack(side="left")
        self._make_button(action_bar, "Edit", self._edit_selected_task, "btn_bg", "btn_fg").pack(side="left", padx=6)
        self._make_button(action_bar, "Delete", self._delete_selected_task, "btn_bg", "btn_fg").pack(side="left")
        self._make_button(action_bar, "Mark Complete", self._toggle_complete, "btn_bg", "btn_fg").pack(side="left", padx=6)
        self._make_button(action_bar, "Export CSV", self._export_csv, "btn_bg", "btn_fg").pack(side="left")
        self._make_button(action_bar, "Statistics", self._open_dashboard, "btn_bg", "btn_fg").pack(side="left", padx=6)

        self.status_bar = tk.Label(self, text="Ready", anchor="w", bg=c["status_bg"], fg=c["status_fg"])
        self.status_bar.pack(fill="x", side="bottom")
        self._themed(self.status_bar, bg="status_bg", fg="status_fg")

    def _build_toolbar(self):
        c = self.theme.colors
        toolbar = tk.Frame(self, bg=c["toolbar_bg"], height=48)
        toolbar.pack(fill="x")
        self._themed(toolbar, bg="toolbar_bg")

        title_lbl = tk.Label(toolbar, text="\U0001F4C5  Task Management with Calendar Integration",
                              bg=c["toolbar_bg"], fg=c["toolbar_fg"], font=("Segoe UI", 13, "bold"))
        title_lbl.pack(side="left", padx=16, pady=10)
        self._themed(title_lbl, bg="toolbar_bg", fg="toolbar_fg")

        self.theme_btn = tk.Button(toolbar, text="\U0001F319 Dark Mode", command=self._toggle_theme,
                                    relief="flat", cursor="hand2", bg=c["btn_bg"], fg=c["btn_fg"])
        self.theme_btn.pack(side="right", padx=16, pady=8)
        self._themed(self.theme_btn, bg="btn_bg", fg="btn_fg")

    def _build_filter_bar(self):
        c = self.theme.colors
        bar = tk.Frame(self, bg=c["app_bg"])
        bar.pack(fill="x", padx=12, pady=8)
        self._themed(bar, bg="app_bg")

        search_lbl = tk.Label(bar, text="\U0001F50D", bg=c["app_bg"], fg=c["text"])
        search_lbl.pack(side="left", padx=(0, 4))
        self._themed(search_lbl, bg="app_bg", fg="text")

        search_entry = tk.Entry(bar, textvariable=self.search_var, width=24)
        search_entry.pack(side="left", padx=(0, 10))
        search_entry.bind("<KeyRelease>", lambda e: self._refresh_task_list())

        self.category_combo = ttk.Combobox(bar, textvariable=self.category_filter_var,
                                            values=["All"], state="readonly", width=14)
        self.category_combo.pack(side="left", padx=4)
        self.category_combo.bind("<<ComboboxSelected>>", lambda e: self._refresh_task_list())

        priority_combo = ttk.Combobox(bar, textvariable=self.priority_filter_var,
                                       values=["All", "High", "Medium", "Low"],
                                       state="readonly", width=10)
        priority_combo.pack(side="left", padx=4)
        priority_combo.bind("<<ComboboxSelected>>", lambda e: self._refresh_task_list())

        status_combo = ttk.Combobox(bar, textvariable=self.status_filter_var,
                                     values=["All", "Pending", "Completed"],
                                     state="readonly", width=10)
        status_combo.pack(side="left", padx=4)
        status_combo.bind("<<ComboboxSelected>>", lambda e: self._refresh_task_list())

        clear_btn = self._make_button(bar, "Clear Filters", self._clear_filters, "btn_bg", "btn_fg")
        clear_btn.pack(side="left", padx=6)

    def _make_button(self, parent, text, command, bg_key, fg_key):
        c = self.theme.colors
        btn = tk.Button(parent, text=text, command=command, bg=c[bg_key], fg=c[fg_key],
                         relief="flat", cursor="hand2", padx=10, pady=5)
        self._themed(btn, bg=bg_key, fg=fg_key)
        return btn

    # ---------- Data helpers ----------

    def _get_marked_days(self, year, month):
        return self.db.get_dates_with_tasks(year, month)

    def _on_date_selected(self, date_str):
        self._refresh_task_list()

    def _clear_filters(self):
        self.search_var.set("")
        self.category_filter_var.set("All")
        self.priority_filter_var.set("All")
        self.status_filter_var.set("All")
        self._refresh_task_list()

    def _refresh_category_options(self):
        categories = ["All"] + self.db.get_all_categories()
        self.category_combo["values"] = categories

    def _filters_active(self):
        return bool(self.search_var.get().strip()) or \
               self.category_filter_var.get() != "All" or \
               self.priority_filter_var.get() != "All" or \
               self.status_filter_var.get() != "All"

    def _refresh_task_list(self):
        self._refresh_category_options()

        for row in self.tree.get_children():
            self.tree.delete(row)

        if self._filters_active():
            tasks = self.db.search_tasks(
                keyword=self.search_var.get().strip(),
                category=self.category_filter_var.get(),
                priority=self.priority_filter_var.get(),
                status=self.status_filter_var.get(),
            )
            self.list_title.config(text=f"Filtered Results ({len(tasks)})")
        elif self.view_mode.get() == "date":
            date_str = self.calendar_frame.get_selected_date_str()
            tasks = self.db.get_tasks_by_date(date_str)
            self.list_title.config(text=f"Tasks on {date_str}")
        else:
            tasks = self.db.get_all_tasks()
            self.list_title.config(text="All Tasks")

        for task in tasks:
            tags = [task["priority"]]
            if task["status"] == "Completed":
                tags.append("completed")
            self.tree.insert(
                "", "end", iid=str(task["id"]),
                values=(task["title"], task["due_date"], task["due_time"] or "-",
                        task["priority"], task.get("category") or "General", task["status"]),
                tags=tuple(tags)
            )

        self._last_shown_tasks = tasks
        self.status_bar.config(text=f"{len(tasks)} task(s) shown  |  Last refreshed {datetime.now().strftime('%H:%M:%S')}")

    def _get_selected_task_id(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("No selection", "Please select a task first.")
            return None
        return int(selection[0])

    # ---------- Actions ----------

    def _add_task(self):
        default_date = self.calendar_frame.get_selected_date_str()
        dialog = TaskDialog(self, default_date=default_date, category_options=self.db.get_all_categories())
        if dialog.result:
            data = dialog.result
            self.db.add_task(
                data["title"], data["description"], data["due_date"],
                data["due_time"], data["priority"], data["reminder_minutes"], data["category"]
            )
            self.calendar_frame.refresh()
            self._refresh_task_list()
            self.status_bar.config(text=f"Added task '{data['title']}'.")

    def _edit_selected_task(self):
        task_id = self._get_selected_task_id()
        if task_id is None:
            return
        task = self.db.get_task(task_id)
        if not task:
            return
        dialog = TaskDialog(self, task=task, category_options=self.db.get_all_categories())
        if dialog.result:
            data = dialog.result
            self.db.update_task(
                task_id, data["title"], data["description"], data["due_date"],
                data["due_time"], data["priority"], data["reminder_minutes"], data["category"]
            )
            self.calendar_frame.refresh()
            self._refresh_task_list()
            self.status_bar.config(text=f"Updated task '{data['title']}'.")

    def _delete_selected_task(self):
        task_id = self._get_selected_task_id()
        if task_id is None:
            return
        if messagebox.askyesno("Confirm Delete", "Delete the selected task?"):
            self.db.delete_task(task_id)
            self.calendar_frame.refresh()
            self._refresh_task_list()
            self.status_bar.config(text="Task deleted.")

    def _toggle_complete(self):
        task_id = self._get_selected_task_id()
        if task_id is None:
            return
        task = self.db.get_task(task_id)
        new_status = "Pending" if task["status"] == "Completed" else "Completed"
        self.db.set_status(task_id, new_status)
        self._refresh_task_list()
        self.status_bar.config(text=f"Marked task as {new_status}.")

    def _export_csv(self):
        tasks = getattr(self, "_last_shown_tasks", None) or self.db.get_all_tasks()
        if not tasks:
            messagebox.showinfo("Nothing to export", "There are no tasks to export.")
            return
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="tasks_export.csv",
        )
        if not filepath:
            return
        export_tasks_to_csv(tasks, filepath)
        self.status_bar.config(text=f"Exported {len(tasks)} task(s) to {filepath}")
        messagebox.showinfo("Export Complete", f"Exported {len(tasks)} task(s) to:\n{filepath}")

    def _open_dashboard(self):
        DashboardWindow(self, self.db, self.theme.colors)

    def _on_close(self):
        self.reminder_service.stop()
        self.destroy()