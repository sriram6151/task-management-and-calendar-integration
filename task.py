"""
task.py
Simple data class representing a Task, used to pass data between
the database layer and the GUI layer in a structured way.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Task:
    id: Optional[int]
    title: str
    description: str
    due_date: str          # YYYY-MM-DD
    due_time: str          # HH:MM (24-hour) or ""
    priority: str          # "High" | "Medium" | "Low"
    status: str            # "Pending" | "Completed"
    reminder_minutes: int  # minutes before due_time to remind, 0 = no reminder
    category: str = "General"
    created_at: str = ""

    @staticmethod
    def from_dict(row: dict) -> "Task":
        return Task(
            id=row.get("id"),
            title=row.get("title", ""),
            description=row.get("description", ""),
            due_date=row.get("due_date", ""),
            due_time=row.get("due_time", ""),
            priority=row.get("priority", "Medium"),
            status=row.get("status", "Pending"),
            reminder_minutes=row.get("reminder_minutes", 0),
            category=row.get("category", "General"),
            created_at=row.get("created_at", ""),
        )

    def is_completed(self) -> bool:
        return self.status == "Completed"