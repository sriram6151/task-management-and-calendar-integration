"""
database.py
Handles all SQLite database operations for the Task Management application.
"""

import sqlite3
import os
from datetime import datetime

DB_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tasks.db")


class Database:
    """Wraps all SQLite CRUD operations for tasks."""

    def __init__(self, db_path=DB_FILE):
        self.db_path = db_path
        self._create_table()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _create_table(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                due_date TEXT NOT NULL,
                due_time TEXT,
                priority TEXT DEFAULT 'Medium',
                status TEXT DEFAULT 'Pending',
                reminder_minutes INTEGER DEFAULT 0,
                category TEXT DEFAULT 'General',
                created_at TEXT
            )
        """)
        conn.commit()
        # Lightweight migration for databases created before "category" existed.
        cursor.execute("PRAGMA table_info(tasks)")
        existing_cols = {row["name"] for row in cursor.fetchall()}
        if "category" not in existing_cols:
            cursor.execute("ALTER TABLE tasks ADD COLUMN category TEXT DEFAULT 'General'")
            conn.commit()
        conn.close()

    def add_task(self, title, description, due_date, due_time, priority, reminder_minutes, category="General"):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks (title, description, due_date, due_time, priority,
                                status, reminder_minutes, category, created_at)
            VALUES (?, ?, ?, ?, ?, 'Pending', ?, ?, ?)
        """, (title, description, due_date, due_time, priority, reminder_minutes,
              category or "General", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return new_id

    def update_task(self, task_id, title, description, due_date, due_time, priority, reminder_minutes, category="General"):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE tasks
            SET title = ?, description = ?, due_date = ?, due_time = ?,
                priority = ?, reminder_minutes = ?, category = ?
            WHERE id = ?
        """, (title, description, due_date, due_time, priority, reminder_minutes,
              category or "General", task_id))
        conn.commit()
        conn.close()

    def delete_task(self, task_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        conn.close()

    def set_status(self, task_id, status):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
        conn.commit()
        conn.close()

    def get_task(self, task_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_all_tasks(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks ORDER BY due_date ASC, due_time ASC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_tasks_by_date(self, date_str):
        """date_str format: YYYY-MM-DD"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM tasks WHERE due_date = ?
            ORDER BY due_time ASC
        """, (date_str,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_dates_with_tasks(self, year, month):
        """Return a set of day numbers (int) in the given month/year that have tasks."""
        conn = self._get_connection()
        cursor = conn.cursor()
        prefix = f"{year:04d}-{month:02d}-"
        cursor.execute("SELECT due_date FROM tasks WHERE due_date LIKE ?", (prefix + "%",))
        rows = cursor.fetchall()
        conn.close()
        days = set()
        for r in rows:
            try:
                day = int(r["due_date"].split("-")[2])
                days.add(day)
            except (IndexError, ValueError):
                continue
        return days

    def search_tasks(self, keyword="", category=None, priority=None, status=None):
        """Flexible search/filter across title+description, category, priority, status.
        Any filter left as None/"" is ignored (i.e. matches everything)."""
        conn = self._get_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM tasks WHERE 1=1"
        params = []

        if keyword:
            query += " AND (title LIKE ? OR description LIKE ?)"
            like = f"%{keyword}%"
            params.extend([like, like])
        if category and category != "All":
            query += " AND category = ?"
            params.append(category)
        if priority and priority != "All":
            query += " AND priority = ?"
            params.append(priority)
        if status and status != "All":
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY due_date ASC, due_time ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_all_categories(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM tasks WHERE category IS NOT NULL ORDER BY category ASC")
        rows = cursor.fetchall()
        conn.close()
        cats = [r["category"] for r in rows if r["category"]]
        return cats or ["General"]

    def get_stats(self):
        """Return summary statistics used by the dashboard view."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) AS c FROM tasks")
        total = cursor.fetchone()["c"]

        cursor.execute("SELECT COUNT(*) AS c FROM tasks WHERE status = 'Completed'")
        completed = cursor.fetchone()["c"]

        pending = total - completed

        today = datetime.now().strftime("%Y-%m-%d")
        cursor.execute("""
            SELECT COUNT(*) AS c FROM tasks
            WHERE status != 'Completed' AND due_date < ?
        """, (today,))
        overdue = cursor.fetchone()["c"]

        cursor.execute("SELECT priority, COUNT(*) AS c FROM tasks GROUP BY priority")
        by_priority = {row["priority"]: row["c"] for row in cursor.fetchall()}

        cursor.execute("SELECT category, COUNT(*) AS c FROM tasks GROUP BY category")
        by_category = {row["category"] or "General": row["c"] for row in cursor.fetchall()}

        conn.close()
        return {
            "total": total,
            "completed": completed,
            "pending": pending,
            "overdue": overdue,
            "by_priority": by_priority,
            "by_category": by_category,
        }

    def get_upcoming_tasks(self, limit=10):
        conn = self._get_connection()
        cursor = conn.cursor()
        today = datetime.now().strftime("%Y-%m-%d")
        cursor.execute("""
            SELECT * FROM tasks
            WHERE due_date >= ? AND status != 'Completed'
            ORDER BY due_date ASC, due_time ASC
            LIMIT ?
        """, (today, limit))
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]