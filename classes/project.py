from uuid import UUID, uuid4
from typing import List, Optional, Dict
from .file import ProjectFile
from .assignment import Assignment
import json
from pathlib import Path
from datetime import datetime
import re

def generate_slug(name: str) -> str:
    """
    Generate a URL-safe slug from a project name.
    
    Args:
        name: The project name to convert to a slug
        
    Returns:
        A URL-safe string that closely resembles the original name
    """
    # Convert to lowercase
    slug = name.lower()
    
    # Replace spaces and special characters with hyphens
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    
    # Replace multiple consecutive hyphens with a single hyphen
    slug = re.sub(r'-+', '-', slug)
    
    return slug

class Project:
    """Represents a project containing files and assignments."""
    
    def __init__(self, id: UUID, name: str, slug: str):
        """
        Args:
            id: Unique identifier
            name: Project name
            slug: URL-friendly project identifier
        """
        self.id = id
        self.name = name
        self.slug = slug
        self.created_at = datetime.now()
        self.files: List[ProjectFile] = []
        self.assignments: List[Assignment] = []

    def add_file(self, file: ProjectFile) -> None:
        """
        Add a file to the project.
        
        Args:
            file: The ProjectFile instance to add
        """
        # Check if file already exists
        existing_file = next((f for f in self.files if str(f.id) == str(file.id)), None)
        if not existing_file:
            self.files.append(file)

    def to_dict(self) -> dict:
        """Convert project to dictionary for JSON serialization."""
        return {
            "id": str(self.id),
            "name": self.name,
            "slug": self.slug,
            "created_at": self.created_at.isoformat(),
            "files": [file.to_dict() for file in self.files],
            "assignments": [assignment.to_dict() for assignment in self.assignments]
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Project':
        """Create Project instance from dictionary data."""
        instance = cls(
            id=UUID(data["id"]),
            name=data["name"],
            slug=data["slug"]
        )
        instance.created_at = datetime.fromisoformat(data["created_at"])
        instance.files = [ProjectFile.from_dict(file_data) for file_data in data["files"]]
        instance.assignments = [Assignment.from_dict(assignment_data) for assignment_data in data["assignments"]]
        return instance

class ProjectManager:
    """Manages project operations including creation and persistence."""
    
    def __init__(self, db_path: str = "data/projects.json"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._load_projects()

    def _load_projects(self) -> None:
        """Load projects from the database file."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                data = json.load(f)
                self.projects = {
                    user_id: {
                        str(project_id): Project.from_dict(project_data)
                        for project_id, project_data in user_projects.items()
                    }
                    for user_id, user_projects in data.items()
                }
        else:
            self.projects = {}
            self._save_projects()

    def _save_projects(self) -> None:
        """Save projects to the database file."""
        with open(self.db_path, 'w') as f:
            json.dump({
                user_id: {
                    str(project_id): project.to_dict()
                    for project_id, project in user_projects.items()
                }
                for user_id, user_projects in self.projects.items()
            }, f, indent=2)

    def create_project(self, user_id: str, name: str) -> Optional[Project]:
        """Create a new project for a user."""
        if user_id not in self.projects:
            self.projects[user_id] = {}
            
        # Generate a unique slug from the name
        base_slug = generate_slug(name)
        slug = base_slug
        counter = 1
        
        # Ensure slug uniqueness
        while any(p.slug == slug for p in self.projects[user_id].values()):
            slug = f"{base_slug}-{counter}"
            counter += 1
            
        project = Project(
            id=uuid4(),
            name=name,
            slug=slug
        )
        
        self.projects[user_id][str(project.id)] = project
        self._save_projects()
        return project

    def get_project_by_slug(self, user_id: str, slug: str) -> Optional[Project]:
        """Get a project by its slug for a specific user."""
        user_projects = self.projects.get(user_id, {})
        return next((p for p in user_projects.values() if p.slug == slug), None)

    def get_project_by_id(self, user_id: str, project_id: str) -> Optional[Project]:
        """Get a project by its ID for a specific user."""
        user_projects = self.projects.get(user_id, {})
        return user_projects.get(project_id)

    def get_user_projects(self, user_id: str) -> List[Project]:
        """Get all projects for a user."""
        return list(self.projects.get(user_id, {}).values())
