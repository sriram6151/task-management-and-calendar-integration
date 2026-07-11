"""
export.py
Utility for exporting task data to CSV files.
"""

import csv


def export_tasks_to_csv(tasks, filepath):
    fieldnames = [
        "id",
        "title",
        "description",
        "due_date",
        "due_time",
        "priority",
        "status",
        "reminder_minutes",
        "category",
        "created_at",
    ]
    with open(filepath, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for task in tasks:
            writer.writerow({key: task.get(key, "") for key in fieldnames})
