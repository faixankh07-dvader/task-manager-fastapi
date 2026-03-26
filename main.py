import json
from datetime import datetime
import os


class Task:
    def __init__(self, name, deadline=None, status="Pending",
                 created_at=None, completed_at=None):

        self.name = name
        self.deadline = deadline
        self.status = status
        self.created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.completed_at = completed_at

    def mark_completed(self):
        # FIX 3: Prevent marking an already-completed task as completed again
        if self.status == "Completed":
            print("Task is already completed.")
            return False
        self.status = "Completed"
        self.completed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return True

    def to_dict(self):
        return {
            "name": self.name,
            "status": self.status,
            "deadline": self.deadline,
            "created_at": self.created_at,
            "completed_at": self.completed_at
        }


class TaskManager:
    def __init__(self, filename="tasks.json"):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.filename = os.path.join(base_dir, filename)

        self.filename = filename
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
                        task["status"],
                        task.get("created_at"),
                        task.get("completed_at")
                    )
                    for task in data
                ]
        except FileNotFoundError:
            self.tasks = []

    def save_tasks(self):
        with open(self.filename, "w") as file:
            json.dump([task.to_dict() for task in self.tasks], file, indent=4)

    def add_task(self):
        name = input("Enter task: ").strip()

        if not name:
            print("Task name cannot be empty.")
            return

        deadline = input("Enter deadline (YYYY-MM-DD) or press Enter to skip: ").strip()

        if deadline == "":
            deadline = None
        else:
            # FIX 2: Validate the deadline format before saving
            try:
                datetime.strptime(deadline, "%Y-%m-%d")
            except ValueError:
                print("Invalid date format. Please use YYYY-MM-DD. Task not added.")
                return

        task = Task(name, deadline)
        self.tasks.append(task)
        self.save_tasks()

        print("Task added successfully!")

    def view_tasks(self):
        if not self.tasks:
            print("No tasks available.")
            return

        print("\nYour Tasks:\n")

        for i, task in enumerate(self.tasks, start=1):
            print(f"{i}. {task.name}")
            print(f"   Status: {task.status}")
            print(f"   Created: {task.created_at}")

            if task.deadline:
                print(f"   Deadline: {task.deadline}")

            if task.completed_at:
                print(f"   Completed: {task.completed_at}")

            print()

    def complete_task(self):
        self.view_tasks()

        if not self.tasks:
            return

        # FIX 1 & 4: Use specific exceptions and validate index range
        try:
            num = int(input("Enter task number: ")) - 1
            if num < 0 or num >= len(self.tasks):
                print("Invalid task number.")
                return
            self.tasks[num].mark_completed()
            self.save_tasks()
            print("Task completed!")

        except ValueError:
            print("Please enter a valid number.")

    def delete_task(self):
        self.view_tasks()

        if not self.tasks:
            return

        # FIX 1 & 4: Use specific exceptions and validate index range
        try:
            num = int(input("Enter task number: ")) - 1
            if num < 0 or num >= len(self.tasks):
                print("Invalid task number.")
                return
            removed = self.tasks.pop(num)
            self.save_tasks()
            print(f"Deleted task: {removed.name}")

        except ValueError:
            print("Please enter a valid number.")


def menu():
    manager = TaskManager()

    while True:

        print("\n===== TASK MANAGER =====")
        print("1. Add Task")
        print("2. View Tasks")
        print("3. Complete Task")
        print("4. Delete Task")
        print("5. Exit")

        choice = input("Choose option: ")

        if choice == "1":
            manager.add_task()

        elif choice == "2":
            manager.view_tasks()

        elif choice == "3":
            manager.complete_task()

        elif choice == "4":
            manager.delete_task()

        elif choice == "5":
            break

        else:
            print("Invalid option")


if __name__ == "__main__":
    menu()