from sqlalchemy.orm import Session
from sqlalchemy import asc, case
from models import Task
from schemas import TaskCreate
from datetime import datetime


PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def _is_overdue(task: Task) -> bool:
    if task.deadline and task.status == "Pending":
        return datetime.strptime(task.deadline, "%Y-%m-%d") < datetime.now()
    return False


def _attach_overdue(tasks: list[Task]) -> list[dict]:
    """Convert Task ORM objects to dicts and attach is_overdue flag."""
    result = []
    for t in tasks:
        d = {c.name: getattr(t, c.name) for c in t.__table__.columns}
        d["is_overdue"] = _is_overdue(t)
        result.append(d)
    return result


# ── Create ────────────────────────────────────────────────────────────────────


def create_task(db: Session, task: TaskCreate) -> dict:
    db_task = Task(
        name=task.name,
        priority=task.priority,
        deadline=task.deadline,
        status="Pending",
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return _attach_overdue([db_task])[0]


# ── Read ──────────────────────────────────────────────────────────────────────


def get_tasks(db: Session) -> list[dict]:
    tasks = db.query(Task).all()
    return _attach_overdue(tasks)


def get_task_or_none(db: Session, task_id: int) -> Task | None:
    return db.query(Task).filter(Task.id == task_id).first()


# ── Complete ──────────────────────────────────────────────────────────────────


def complete_task(db: Session, task_id: int) -> dict | None:
    task = get_task_or_none(db, task_id)
    if not task:
        return None
    if task.status == "Completed":
        # Return as-is; caller will handle the 400
        return {"already_completed": True, **_attach_overdue([task])[0]}
    task.status = "Completed"
    task.completed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db.commit()
    db.refresh(task)
    return _attach_overdue([task])[0]


# ── Delete ────────────────────────────────────────────────────────────────────


def delete_task(db: Session, task_id: int) -> dict | None:
    task = get_task_or_none(db, task_id)
    if not task:
        return None
    snapshot = _attach_overdue([task])[0]
    db.delete(task)
    db.commit()
    return snapshot


# ── Filter ────────────────────────────────────────────────────────────────────


def filter_tasks(db: Session, by: str, value: str) -> list[dict]:
    """
    by='status'   → value: Pending | Completed
    by='priority' → value: High | Medium | Low
    by='overdue'  → value ignored; returns all overdue pending tasks
    """
    if by == "overdue":
        tasks = db.query(Task).filter(Task.status == "Pending").all()
        overdue = [t for t in tasks if _is_overdue(t)]
        return _attach_overdue(overdue)

    if by == "status":
        tasks = db.query(Task).filter(Task.status == value).all()
    elif by == "priority":
        tasks = db.query(Task).filter(Task.priority == value).all()
    else:
        tasks = []

    return _attach_overdue(tasks)


# ── Sort ──────────────────────────────────────────────────────────────────────


def sort_tasks(db: Session, by: str) -> list[dict]:
    """
    by='priority' → High first
    by='deadline' → earliest first, nulls last
    by='status'   → Pending first
    """
    if by == "priority":
        priority_case = case(
            (Task.priority == "High", 0),
            (Task.priority == "Medium", 1),
            (Task.priority == "Low", 2),
            else_=3,
        )
        tasks = db.query(Task).order_by(priority_case).all()

    elif by == "deadline":
        # NULLs last: tasks with deadline first, sorted asc
        tasks = (
            db.query(Task)
            .order_by(Task.deadline.is_(None).asc(), asc(Task.deadline))
            .all()
        )

    elif by == "status":
        status_case = case(
            (Task.status == "Pending", 0), (Task.status == "Completed", 1), else_=2
        )
        tasks = db.query(Task).order_by(status_case).all()

    else:
        tasks = db.query(Task).all()

    return _attach_overdue(tasks)


# ── Summary ───────────────────────────────────────────────────────────────────


def get_summary(db: Session) -> dict:
    tasks = db.query(Task).all()
    total = len(tasks)
    completed = sum(1 for t in tasks if t.status == "Completed")
    overdue = sum(1 for t in tasks if _is_overdue(t))
    return {
        "total": total,
        "completed": completed,
        "pending": total - completed,
        "overdue": overdue,
        "high_priority": sum(1 for t in tasks if t.priority == "High"),
        "medium_priority": sum(1 for t in tasks if t.priority == "Medium"),
        "low_priority": sum(1 for t in tasks if t.priority == "Low"),
    }
