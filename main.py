"""
main.py
Entry point for the Task Management with Calendar Integration application.

Run with:
    python main.py
"""

from gui.app import TaskManagerApp


def main():
    app = TaskManagerApp()
    app.mainloop()


if __name__ == "__main__":
    main()