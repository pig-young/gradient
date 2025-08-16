from datetime import datetime
import json
from pathlib import Path
from uuid import UUID, uuid4
from typing import List, Optional

class Assignment:
    """Represents a project assignment with due date and visual properties."""
    
    def __init__(self, id: UUID, name: str, due_date: datetime, color: str, completed: bool = False):
        """
        Args:
            id: Unique identifier
            name: Assignment name
            due_date: Assignment deadline
            color: Hex color code for UI representation
            completed: Whether the assignment is completed
        """
        self.id = id
        self.name = name
        self.due_date = due_date
        self.color = color  # hexcode
        self.completed = completed

    def to_dict(self) -> dict:
        """Convert assignment to dictionary for JSON serialization."""
        return {
            "id": str(self.id),
            "name": self.name,
            "due_date": self.due_date.isoformat(),
            "color": self.color,
            "completed": self.completed
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Assignment':
        """Create Assignment instance from dictionary data."""
        return cls(
            id=UUID(data["id"]),
            name=data["name"],
            due_date=datetime.fromisoformat(data["due_date"]),
            color=data["color"],
            completed=data.get("completed", False)
        )

class AssignmentManager:
    """Manages assignment operations including creation and persistence."""
    
    def __init__(self, db_path: str = "data/assignments.json"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._load_assignments()

    def _load_assignments(self) -> None:
        """Load assignments from the database file."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                data = json.load(f)
                self.assignments = {
                    project_id: {
                        str(assignment_id): Assignment.from_dict(assignment_data)
                        for assignment_id, assignment_data in project_assignments.items()
                    }
                    for project_id, project_assignments in data.items()
                }
        else:
            self.assignments = {}
            self._save_assignments()

    def _save_assignments(self) -> None:
        """Save assignments to the database file."""
        with open(self.db_path, 'w') as f:
            json.dump({
                project_id: {
                    str(assignment_id): assignment.to_dict()
                    for assignment_id, assignment in project_assignments.items()
                }
                for project_id, project_assignments in self.assignments.items()
            }, f, indent=2)

    def create_assignment(self, project_id: str, name: str, due_date: datetime, color: str) -> Optional[Assignment]:
        """Create a new assignment for a project."""
        if project_id not in self.assignments:
            self.assignments[project_id] = {}
            
        assignment = Assignment(
            id=uuid4(),
            name=name,
            due_date=due_date,
            color=color
        )
        
        self.assignments[project_id][str(assignment.id)] = assignment
        self._save_assignments()
        return assignment

    def get_project_assignments(self, project_id: str) -> List[Assignment]:
        """Get all assignments for a project."""
        return list(self.assignments.get(project_id, {}).values())

    def get_today_assignments(self, project_id: str) -> List[Assignment]:
        """Get assignments due today for a project."""
        today = datetime.now().date()
        return [
            assignment for assignment in self.get_project_assignments(project_id)
            if assignment.due_date.date() == today
        ]
