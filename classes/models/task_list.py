from typing import List, Optional
from pydantic import Field
from datetime import datetime
from enum import Enum
from .base import BaseSchema

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class Status(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    DONE = "done"

class Subtask(BaseSchema):
    title: str = Field(description="Title of the subtask")
    description: Optional[str] = Field(None, description="Optional description of the subtask")
    status: Status = Field(default=Status.TODO, description="Current status of the subtask")
    due_date: Optional[datetime] = Field(None, description="Optional due date for the subtask")
    
    def update_status(self, new_status: Status) -> None:
        """Update the status of the subtask."""
        self.status = new_status

class Task(BaseSchema):
    title: str = Field(description="Title of the task")
    description: str = Field(description="Description of the task")
    priority: Priority = Field(default=Priority.MEDIUM, description="Priority level of the task")
    status: Status = Field(default=Status.TODO, description="Current status of the task")
    due_date: Optional[datetime] = Field(None, description="Optional due date for the task")
    subtasks: List[Subtask] = Field(default_factory=list, description="List of subtasks")
    tags: List[str] = Field(default_factory=list, description="Optional tags to categorize the task")
    estimated_hours: Optional[float] = Field(None, description="Estimated time to complete in hours")
    
    def add_subtask(self, title: str, description: Optional[str] = None, due_date: Optional[datetime] = None) -> Subtask:
        """Add a new subtask to the task."""
        subtask = Subtask(
            title=title,
            description=description,
            due_date=due_date
        )
        self.subtasks.append(subtask)
        return subtask
    
    def update_status(self, new_status: Status) -> None:
        """Update the status of the task."""
        self.status = new_status
    
    def update_priority(self, new_priority: Priority) -> None:
        """Update the priority of the task."""
        self.priority = new_priority
    
    def get_subtasks_by_status(self, status: Status) -> List[Subtask]:
        """Get all subtasks with the specified status."""
        return [st for st in self.subtasks if st.status == status]
    
    def is_overdue(self) -> bool:
        """Check if the task is overdue."""
        if not self.due_date:
            return False
        return datetime.now() > self.due_date

class TaskList(BaseSchema):
    title: str = Field(description="Title of the task list")
    description: str = Field(description="Description of what the task list covers")
    tasks: List[Task] = Field(description="List of tasks")
    tags: List[str] = Field(default_factory=list, description="Optional tags for the entire task list")
    total_estimated_hours: Optional[float] = Field(None, description="Total estimated hours for all tasks")
    
    def add_task(self, task: Task) -> None:
        """Add a new task to the list."""
        self.tasks.append(task)
        self._update_total_estimated_hours()
    
    def get_tasks_by_priority(self, priority: Priority) -> List[Task]:
        """Get all tasks with the specified priority."""
        return [task for task in self.tasks if task.priority == priority]
    
    def get_tasks_by_status(self, status: Status) -> List[Task]:
        """Get all tasks with the specified status."""
        return [task for task in self.tasks if task.status == status]
    
    def get_overdue_tasks(self) -> List[Task]:
        """Get all overdue tasks."""
        return [task for task in self.tasks if task.is_overdue()]
    
    def _update_total_estimated_hours(self) -> None:
        """Update the total estimated hours based on all tasks."""
        total = sum(task.estimated_hours or 0 for task in self.tasks)
        self.total_estimated_hours = total if total > 0 else None
    
    def get_progress_percentage(self) -> float:
        """Calculate the progress percentage based on completed tasks."""
        if not self.tasks:
            return 0.0
        completed = len([task for task in self.tasks if task.status == Status.DONE])
        return (completed / len(self.tasks)) * 100
