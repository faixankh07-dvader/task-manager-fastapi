from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime


class TaskCreate(BaseModel):
    name: str
    deadline: Optional[str] = None
    priority: str = "Medium"

    @field_validator("name")
    @classmethod
    def name_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError("Task name cannot be empty.")
        return v.strip()

    @field_validator("priority")
    @classmethod
    def priority_must_be_valid(cls, v):
        valid = {"High", "Medium", "Low"}
        if v.capitalize() not in valid:
            raise ValueError(f"Priority must be one of: {', '.join(valid)}")
        return v.capitalize()

    @field_validator("deadline")
    @classmethod
    def deadline_must_be_valid_date(cls, v):
        if v is not None and v.strip() != "":
            try:
                datetime.strptime(v, "%Y-%m-%d")
            except ValueError:
                raise ValueError("Deadline must be in YYYY-MM-DD format.")
        return v


class TaskResponse(BaseModel):
    id: int
    name: str
    status: str
    priority: str
    deadline: Optional[str]
    created_at: str
    completed_at: Optional[str]
    is_overdue: bool = False

    class Config:
        from_attributes = True


class SummaryResponse(BaseModel):
    total: int
    completed: int
    pending: int
    overdue: int
    high_priority: int
    medium_priority: int
    low_priority: int
