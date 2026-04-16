from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Literal

import models
import crud
from database import SessionLocal, engine
from schemas import TaskCreate, TaskResponse, SummaryResponse

# Create tables on startup
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Task Manager API")


# ── DB Dependency ─────────────────────────────────────────────────────────────


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Routes ────────────────────────────────────────────────────────────────────


@app.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """Add a new task."""
    return crud.create_task(db, task)


@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(db: Session = Depends(get_db)):
    """View all tasks."""
    return crud.get_tasks(db)


@app.put("/tasks/{task_id}/complete", response_model=TaskResponse)
def complete_task(task_id: int, db: Session = Depends(get_db)):
    """Mark a task as completed."""
    result = crud.complete_task(db, task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    if result.get("already_completed"):
        raise HTTPException(status_code=400, detail="Task is already completed.")
    return result


@app.delete("/tasks/{task_id}", response_model=TaskResponse)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """Delete a task by ID."""
    result = crud.delete_task(db, task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    return result


@app.get("/tasks/filter", response_model=list[TaskResponse])
def filter_tasks(
    by: Literal["status", "priority", "overdue"] = Query(
        ..., description="Filter type"
    ),
    value: str = Query(
        None,
        description="Filter value: Pending|Completed for status, High|Medium|Low for priority. Not needed for overdue.",
    ),
    db: Session = Depends(get_db),
):
    """
    Filter tasks by status, priority, or overdue.

    Examples:
    - `/tasks/filter?by=status&value=Pending`
    - `/tasks/filter?by=priority&value=High`
    - `/tasks/filter?by=overdue`
    """
    if by in ("status", "priority") and not value:
        raise HTTPException(
            status_code=422, detail=f"'value' is required when filtering by '{by}'."
        )

    if by == "status" and value not in ("Pending", "Completed"):
        raise HTTPException(
            status_code=422, detail="Status must be 'Pending' or 'Completed'."
        )

    if by == "priority" and value not in ("High", "Medium", "Low"):
        raise HTTPException(
            status_code=422, detail="Priority must be 'High', 'Medium', or 'Low'."
        )

    return crud.filter_tasks(db, by=by, value=value)


@app.get("/tasks/sort", response_model=list[TaskResponse])
def sort_tasks(
    by: Literal["priority", "deadline", "status"] = Query(..., description="Sort type"),
    db: Session = Depends(get_db),
):
    """
    Sort tasks.

    Examples:
    - `/tasks/sort?by=priority`   → High first
    - `/tasks/sort?by=deadline`   → Earliest first, no deadline last
    - `/tasks/sort?by=status`     → Pending first
    """
    return crud.sort_tasks(db, by=by)


@app.get("/tasks/summary", response_model=SummaryResponse)
def get_summary(db: Session = Depends(get_db)):
    """Get task statistics summary."""
    return crud.get_summary(db)
