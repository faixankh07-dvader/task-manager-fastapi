import json
from datetime import datetime
import os


class Task:
    def __init__(
        self,
        name,
        deadline=None,
        priority="Medium",
        status="Pending",
        created_at=None,
        completed_at=None,
    ):

        self.name = name
        self.deadline = deadline
        self.priority = priority
        self.status = status
        self.created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.completed_at = completed_at

    def mark_completed(self):
        if self.status == "Completed":
            print("Task is already completed.")
            return False
        self.status = "Completed"
        self.completed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return True

    def is_overdue(self):
        """Check if a pending task is past its deadline."""
        if self.deadline and self.status == "Pending":
            return datetime.strptime(self.deadline, "%Y-%m-%d") < datetime.now()
        return False

    def to_dict(self):
        return {
            "name": self.name,
            "status": self.status,
            "priority": self.priority,
            "deadline": self.deadline,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }


# Priority ordering for sorting
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


class TaskManager:
    def __init__(self, filename="tasks.json"):
        # BUG FIX 1: The absolute path was computed but then immediately
        # overwritten by the raw filename. Now we keep the absolute path.
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.filename = os.path.join(base_dir, filename)

        self.tasks = []
        self.load_tasks()

    def load_tasks(self):
        try:
            with open(self.filename, "r") as file:
                data = json.load(file)
                self.tasks = [
                    Task(
                        task["name"],
                        task.get("deadline"),
                        task.get("priority", "Medium"),  # Backward-compatible default
                        task["status"],
                        task.get("created_at"),
                        task.get("completed_at"),
                    )
                    for task in data
                ]
        except FileNotFoundError:
            self.tasks = []

    def save_tasks(self):
        with open(self.filename, "w") as file:
            json.dump([task.to_dict() for task in self.tasks], file, indent=4)

    def _pick_task(self, prompt="Enter task number: "):
        """Shared helper: show tasks, get a valid index, return it (0-based) or None."""
        self.view_tasks()
        if not self.tasks:
            return None
        try:
            num = int(input(prompt)) - 1
            if num < 0 or num >= len(self.tasks):
                print("Invalid task number.")
                return None
            return num
        except ValueError:
            print("Please enter a valid number.")
            return None

    def add_task(self):
        name = input("Enter task: ").strip()

        if not name:
            print("Task name cannot be empty.")
            return

        # BUG FIX 3: Warn the user if a task with the same name already exists
        duplicate = next(
            (t for t in self.tasks if t.name.lower() == name.lower()), None
        )
        if duplicate:
            confirm = (
                input(
                    f"A task named '{duplicate.name}' already exists (status: {duplicate.status}). "
                    "Add anyway? (y/n): "
                )
                .strip()
                .lower()
            )
            if confirm != "y":
                print("Task not added.")
                return

        deadline = input("Enter deadline (YYYY-MM-DD) or press Enter to skip: ").strip()
        if deadline == "":
            deadline = None
        else:
            try:
                datetime.strptime(deadline, "%Y-%m-%d")
            except ValueError:
                print("Invalid date format. Please use YYYY-MM-DD. Task not added.")
                return

        print("Select priority:")
        print("  1. High")
        print("  2. Medium (default)")
        print("  3. Low")
        priority_choice = input("Choose (1/2/3) or press Enter for Medium: ").strip()
        priority_map = {"1": "High", "2": "Medium", "3": "Low"}
        priority = priority_map.get(priority_choice, "Medium")

        task = Task(name, deadline, priority)
        self.tasks.append(task)
        self.save_tasks()
        print(f"Task '{name}' added successfully! (Priority: {priority})")

    def view_tasks(self, tasks=None, show_index=True):
        """Display tasks. Accepts an optional pre-filtered list."""
        display = tasks if tasks is not None else self.tasks

        if not display:
            print("No tasks available.")
            return

        print("\nYour Tasks:\n")
        for i, task in enumerate(display, start=1):
            overdue_tag = " ⚠ OVERDUE" if task.is_overdue() else ""
            index_prefix = f"{i}. " if show_index else "   "
            print(f"{index_prefix}{task.name}  [{task.priority} priority]{overdue_tag}")
            print(f"   Status: {task.status}")
            print(f"   Created: {task.created_at}")
            if task.deadline:
                print(f"   Deadline: {task.deadline}")
            if task.completed_at:
                print(f"   Completed: {task.completed_at}")
            print()

    def complete_task(self):
        num = self._pick_task("Enter task number to complete: ")
        if num is None:
            return

        # BUG FIX 2: Only print "Task completed!" when mark_completed actually succeeds
        if self.tasks[num].mark_completed():
            self.save_tasks()
            print("Task marked as completed!")

    def delete_task(self):
        num = self._pick_task("Enter task number to delete: ")
        if num is None:
            return

        confirm = input(f"Delete '{self.tasks[num].name}'? (y/n): ").strip().lower()
        if confirm != "y":
            print("Deletion cancelled.")
            return

        removed = self.tasks.pop(num)
        self.save_tasks()
        print(f"Deleted task: '{removed.name}'")

    def filter_tasks(self):
        """Let the user filter tasks by status or priority."""
        print("\nFilter by:")
        print("  1. Status  (Pending / Completed)")
        print("  2. Priority (High / Medium / Low)")
        print("  3. Overdue tasks")
        choice = input("Choose (1/2/3): ").strip()

        if choice == "1":
            status = input("Enter status (Pending/Completed): ").strip().capitalize()
            filtered = [t for t in self.tasks if t.status == status]
            self.view_tasks(filtered)

        elif choice == "2":
            priority = input("Enter priority (High/Medium/Low): ").strip().capitalize()
            filtered = [t for t in self.tasks if t.priority == priority]
            self.view_tasks(filtered)

        elif choice == "3":
            filtered = [t for t in self.tasks if t.is_overdue()]
            if not filtered:
                print("No overdue tasks.")
            else:
                self.view_tasks(filtered)
        else:
            print("Invalid choice.")

    def sort_tasks(self):
        """Sort task list in-place and display sorted result."""
        print("\nSort by:")
        print("  1. Priority  (High → Low)")
        print("  2. Deadline  (earliest first)")
        print("  3. Status    (Pending first)")
        choice = input("Choose (1/2/3): ").strip()

        if choice == "1":
            self.tasks.sort(key=lambda t: PRIORITY_ORDER.get(t.priority, 1))
            print("Tasks sorted by priority.")

        elif choice == "2":
            # Tasks without deadlines go to the end
            self.tasks.sort(key=lambda t: (t.deadline is None, t.deadline or ""))
            print("Tasks sorted by deadline.")

        elif choice == "3":
            self.tasks.sort(key=lambda t: t.status == "Completed")
            print("Tasks sorted by status.")
        else:
            print("Invalid choice.")
            return

        self.save_tasks()
        self.view_tasks()

    def show_summary(self):
        """Print a quick stats summary."""
        total = len(self.tasks)
        if total == 0:
            print("No tasks yet.")
            return
        completed = sum(1 for t in self.tasks if t.status == "Completed")
        pending = total - completed
        overdue = sum(1 for t in self.tasks if t.is_overdue())
        by_priority = {
            p: sum(1 for t in self.tasks if t.priority == p)
            for p in ("High", "Medium", "Low")
        }

        print("\n===== SUMMARY =====")
        print(f"Total tasks : {total}")
        print(f"Completed   : {completed}")
        print(f"Pending     : {pending}")
        print(f"Overdue     : {overdue}")
        print(f"High        : {by_priority['High']}")
        print(f"Medium      : {by_priority['Medium']}")
        print(f"Low         : {by_priority['Low']}")


def menu():
    manager = TaskManager()

    while True:
        print("\n===== TASK MANAGER =====")
        print("1. Add Task")
        print("2. View Tasks")
        print("3. Complete Task")
        print("4. Delete Task")
        print("5. Filter Tasks")
        print("6. Sort Tasks")
        print("7. Summary")
        print("8. Exit")

        choice = input("Choose option: ").strip()

        if choice == "1":
            manager.add_task()
        elif choice == "2":
            manager.view_tasks()
        elif choice == "3":
            manager.complete_task()
        elif choice == "4":
            manager.delete_task()
        elif choice == "5":
            manager.filter_tasks()
        elif choice == "6":
            manager.sort_tasks()
        elif choice == "7":
            manager.show_summary()
        elif choice == "8":
            print("Goodbye!")
            break
        else:
            print("Invalid option. Please choose 1-8.")


if __name__ == "__main__":
    menu()
