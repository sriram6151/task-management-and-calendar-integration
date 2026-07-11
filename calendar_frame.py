"""
calendar_frame.py
A self-drawn monthly calendar widget built with Tkinter and Python's
built-in `calendar` module (no third-party dependency required).

Features:
- Month / Year navigation (prev, next, "Today")
- Highlights the currently selected day
- Highlights days that have one or more tasks due
- Fires a callback when the user clicks a day
- Supports light/dark theme colors via apply_theme()
"""

import calendar
import tkinter as tk
from datetime import date

DEFAULT_COLORS = {
    "panel_bg": "#ffffff",
    "text": "#1f2d3d",
    "muted_text": "#6b7785",
    "btn_bg": "#e8eef7",
    "today_bg": "#dbe7fb",
    "selected_bg": "#3b6fd1",
    "selected_fg": "#ffffff",
    "accent": "#3b6fd1",
}


class CalendarFrame(tk.Frame):
    def __init__(self, master, on_date_select=None, get_marked_days=None, colors=None, **kwargs):
        """
        on_date_select: callback(date_str) -> called when a day is clicked
        get_marked_days: callback(year, month) -> set of day-numbers with tasks
        colors: theme palette dict (see utils/theme.py); falls back to a light default
        """
        self.colors = {**DEFAULT_COLORS, **(colors or {})}
        super().__init__(master, bg=self.colors["panel_bg"], **kwargs)
        self.on_date_select = on_date_select
        self.get_marked_days = get_marked_days

        today = date.today()
        self.current_year = today.year
        self.current_month = today.month
        self.selected_date = today

        self.day_buttons = {}  # day-number -> tk.Button

        self._build_header()
        self._build_weekday_labels()
        self._build_days_grid()
        self.refresh()

    # ---------- UI construction ----------

    def _build_header(self):
        c = self.colors
        header = tk.Frame(self, bg=c["panel_bg"])
        header.pack(fill="x", pady=(4, 8))
        self.header_frame = header

        prev_btn = tk.Button(header, text="<", width=3, command=self._prev_month,
                              relief="flat", bg=c["btn_bg"], cursor="hand2")
        prev_btn.pack(side="left", padx=4)
        self.prev_btn = prev_btn

        self.title_label = tk.Label(header, text="", font=("Segoe UI", 13, "bold"),
                                     bg=c["panel_bg"], fg=c["text"])
        self.title_label.pack(side="left", expand=True)

        next_btn = tk.Button(header, text=">", width=3, command=self._next_month,
                              relief="flat", bg=c["btn_bg"], cursor="hand2")
        next_btn.pack(side="right", padx=4)
        self.next_btn = next_btn

        today_btn = tk.Button(header, text="Today", command=self._go_today,
                               relief="flat", bg=c["btn_bg"], cursor="hand2")
        today_btn.pack(side="right", padx=4)
        self.today_btn = today_btn

    def _build_weekday_labels(self):
        c = self.colors
        row = tk.Frame(self, bg=c["panel_bg"])
        row.pack(fill="x")
        self.weekday_row = row
        self.weekday_labels = []
        for name in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
            lbl = tk.Label(row, text=name, width=4, font=("Segoe UI", 9, "bold"),
                            bg=c["panel_bg"], fg=c["muted_text"])
            lbl.pack(side="left", expand=True, fill="x")
            self.weekday_labels.append(lbl)

    def _build_days_grid(self):
        self.grid_frame = tk.Frame(self, bg=self.colors["panel_bg"])
        self.grid_frame.pack(fill="both", expand=True)

    # ---------- Theming ----------

    def apply_theme(self, colors):
        self.colors = {**DEFAULT_COLORS, **(colors or {})}
        c = self.colors
        self.configure(bg=c["panel_bg"])
        self.header_frame.configure(bg=c["panel_bg"])
        self.title_label.configure(bg=c["panel_bg"], fg=c["text"])
        self.prev_btn.configure(bg=c["btn_bg"])
        self.next_btn.configure(bg=c["btn_bg"])
        self.today_btn.configure(bg=c["btn_bg"])
        self.weekday_row.configure(bg=c["panel_bg"])
        for lbl in self.weekday_labels:
            lbl.configure(bg=c["panel_bg"], fg=c["muted_text"])
        self.grid_frame.configure(bg=c["panel_bg"])
        self.refresh()

    # ---------- Rendering ----------

    def refresh(self):
        c = self.colors
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        self.day_buttons = {}

        self.title_label.config(
            text=f"{calendar.month_name[self.current_month]} {self.current_year}"
        )

        marked_days = set()
        if self.get_marked_days:
            marked_days = self.get_marked_days(self.current_year, self.current_month)

        cal = calendar.Calendar(firstweekday=0)  # Monday first
        weeks = cal.monthdayscalendar(self.current_year, self.current_month)

        today = date.today()

        for week in weeks:
            week_row = tk.Frame(self.grid_frame, bg=c["panel_bg"])
            week_row.pack(fill="x", expand=True)
            for day in week:
                if day == 0:
                    placeholder = tk.Label(week_row, text="", width=4, bg=c["panel_bg"])
                    placeholder.pack(side="left", expand=True, fill="both", padx=2, pady=2)
                    continue

                is_today = (day == today.day and self.current_month == today.month
                            and self.current_year == today.year)
                is_selected = (day == self.selected_date.day
                                and self.current_month == self.selected_date.month
                                and self.current_year == self.selected_date.year)
                has_tasks = day in marked_days

                bg_color = c["panel_bg"]
                fg_color = c["text"]
                if is_selected:
                    bg_color = c["selected_bg"]
                    fg_color = c["selected_fg"]
                elif is_today:
                    bg_color = c["today_bg"]

                text = str(day) + (" \u2022" if has_tasks and not is_selected else "")
                if has_tasks and is_selected:
                    text = str(day) + " \u25CF"

                btn = tk.Button(
                    week_row, text=text, width=4, relief="flat",
                    bg=bg_color, fg=c["accent"] if has_tasks and not is_selected else fg_color,
                    activebackground=c["btn_bg"], cursor="hand2",
                    font=("Segoe UI", 9, "bold" if (is_today or is_selected) else "normal"),
                    command=lambda d=day: self._select_day(d)
                )
                btn.pack(side="left", expand=True, fill="both", padx=2, pady=2)
                self.day_buttons[day] = btn

    # ---------- Event handlers ----------

    def _select_day(self, day):
        self.selected_date = date(self.current_year, self.current_month, day)
        self.refresh()
        if self.on_date_select:
            self.on_date_select(self.selected_date.strftime("%Y-%m-%d"))

    def _prev_month(self):
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self.refresh()

    def _next_month(self):
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self.refresh()

    def _go_today(self):
        today = date.today()
        self.current_year = today.year
        self.current_month = today.month
        self.selected_date = today
        self.refresh()
        if self.on_date_select:
            self.on_date_select(self.selected_date.strftime("%Y-%m-%d"))

    def get_selected_date_str(self):
        return self.selected_date.strftime("%Y-%m-%d")