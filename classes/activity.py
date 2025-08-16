from datetime import datetime
import json
from pathlib import Path
from uuid import UUID, uuid4
from typing import List, Optional

class Activity:
    """Represents a project activity with start/end time and visual properties."""
    
    def __init__(self, id: UUID, name: str, start_time: datetime, end_time: datetime, color: str, completed: bool = False):
        """
        Args:
            id: Unique identifier
            name: Activity name
            start_time: Activity start datetime
            end_time: Activity end datetime
            color: Hex color code for UI representation
            completed: Whether the activity is completed
        """
        self.id = id
        self.name = name
        self.start_time = start_time
        self.end_time = end_time
        self.color = color
        self.completed = completed

    def to_dict(self) -> dict:
        """Convert activity to dictionary for JSON serialization."""
        return {
            "id": str(self.id),
            "name": self.name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "color": self.color,
            "completed": self.completed
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Activity':
        """Create Activity instance from dictionary data."""
        return cls(
            id=UUID(data["id"]),
            name=data["name"],
            start_time=datetime.fromisoformat(data["start_time"]),
            end_time=datetime.fromisoformat(data["end_time"]),
            color=data["color"],
            completed=data.get("completed", False)
        )

class ActivityManager:
    """Manages activity operations including creation and persistence."""
    
    def __init__(self, db_path: str = "data/activities.json"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._load_activities()

    def _load_activities(self) -> None:
        """Load activities from the database file."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                data = json.load(f)
                self.activities = {
                    project_id: {
                        str(activity_id): Activity.from_dict(activity_data)
                        for activity_id, activity_data in project_activities.items()
                    }
                    for project_id, project_activities in data.items()
                }
        else:
            self.activities = {}
            self._save_activities()

    def _save_activities(self) -> None:
        """Save activities to the database file."""
        with open(self.db_path, 'w') as f:
            json.dump({
                project_id: {
                    str(activity_id): activity.to_dict()
                    for activity_id, activity in project_activities.items()
                }
                for project_id, project_activities in self.activities.items()
            }, f, indent=2)

    def create_activity(self, project_id: str, name: str, start_time: datetime, end_time: datetime, color: str, completed: bool = False) -> Optional[Activity]:
        """Create a new activity for a project."""
        if project_id not in self.activities:
            self.activities[project_id] = {}
        activity = Activity(
            id=uuid4(),
            name=name,
            start_time=start_time,
            end_time=end_time,
            color=color,
            completed=completed
        )
        self.activities[project_id][str(activity.id)] = activity
        self._save_activities()
        return activity

    def get_project_activities(self, project_id: str) -> List[Activity]:
        """Get all activities for a project."""
        return list(self.activities.get(project_id, {}).values())

    def get_today_activities(self, project_id: str) -> List[Activity]:
        """Get activities that start or end today for a project."""
        today = datetime.now().date()
        return [
            activity for activity in self.get_project_activities(project_id)
            if activity.start_time.date() == today or activity.end_time.date() == today
        ] 