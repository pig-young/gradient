from datetime import datetime
from pathlib import Path
from uuid import UUID
import os
import logging
import json
from werkzeug.utils import secure_filename
from uuid import uuid4

logger = logging.getLogger(__name__)

class ProjectFile:
    """Represents a file within a project with metadata and content locations."""
    
    FILES_DATA_PATH = Path('data/files.json')

    @classmethod
    def _load_files_data(cls) -> dict:
        """Load files data from JSON file."""
        try:
            if cls.FILES_DATA_PATH.exists():
                with open(cls.FILES_DATA_PATH, 'r') as f:
                    return json.load(f)
            return {"files": []}
        except Exception as e:
            logger.error(f"Error loading files data: {str(e)}")
            return {"files": []}

    @classmethod
    def _save_files_data(cls, data: dict) -> bool:
        """Save files data to JSON file."""
        try:
            cls.FILES_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(cls.FILES_DATA_PATH, 'w') as f:
                json.dump(data, f, indent=4)
            return True
        except Exception as e:
            logger.error(f"Error saving files data: {str(e)}")
            return False

    @classmethod
    def get_file_by_id(cls, file_id: str) -> 'ProjectFile':
        """Get file by ID from storage."""
        data = cls._load_files_data()
        file_data = next((f for f in data["files"] if f["id"] == file_id), None)
        if file_data:
            return cls.from_dict(file_data)
        return None

    @classmethod
    def get_project_files(cls, project_id: str) -> list['ProjectFile']:
        """Get all files for a project."""
        data = cls._load_files_data()
        return [cls.from_dict(f) for f in data["files"] if f["project_id"] == project_id]

    def __init__(self, id: UUID, name: str, type: str, file_location: Path, project_id: str, size: int = 0, uploaded_at: datetime = None):
        """
        Args:
            id: Unique identifier
            name: File name
            type: File type/extension
            file_location: Path to file content
            project_id: ID of the project this file belongs to
            size: File size in bytes
            uploaded_at: Upload timestamp
        """
        self.id = id
        self.name = name
        self.type = type
        self.size = size
        self.project_id = project_id
        self.uploaded_at = uploaded_at or datetime.now()
        self.created_time = self.uploaded_at
        self.updated_time = self.uploaded_at
        self.file_location = file_location

    def save(self) -> bool:
        """Save file metadata to storage."""
        try:
            data = self._load_files_data()
            
            # Check if file already exists
            existing_file = next((f for f in data["files"] if f["id"] == str(self.id)), None)
            if existing_file:
                # Update existing file
                data["files"] = [f if f["id"] != str(self.id) else self.to_dict() for f in data["files"]]
            else:
                # Add new file
                data["files"].append(self.to_dict())
            
            return self._save_files_data(data)
        except Exception as e:
            logger.error(f"Error saving file metadata: {str(e)}")
            return False

    def delete(self) -> bool:
        """
        Delete the physical file and its associated data.
        
        Returns:
            bool: True if deletion was successful, False otherwise
        """
        try:
            # Delete the physical file if it exists
            if self.file_location.exists():
                self.file_location.unlink()
                logger.info(f"Deleted file: {self.file_location}")
            
            # Remove from storage
            data = self._load_files_data()
            data["files"] = [f for f in data["files"] if f["id"] != str(self.id)]
            self._save_files_data(data)
            
            return True
        except Exception as e:
            logger.error(f"Error deleting file {self.file_location}: {str(e)}")
            return False

    def get_metadata(self) -> dict:
        """Get file metadata for API responses."""
        return {
            "id": str(self.id),
            "filename": self.name,
            "type": self.type,
            "size": self.size,
            "project_id": self.project_id,
            "uploaded_at": self.uploaded_at.isoformat(),
            "url": f'/files/{self.id}'
        }

    def to_dict(self) -> dict:
        """Convert file to dictionary for JSON serialization."""
        return {
            "id": str(self.id),
            "name": self.name,
            "type": self.type,
            "size": self.size,
            "project_id": self.project_id,
            "uploaded_at": self.uploaded_at.isoformat(),
            "created_time": self.created_time.isoformat(),
            "updated_time": self.updated_time.isoformat(),
            "file_location": str(self.file_location)
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'ProjectFile':
        """Create ProjectFile instance from dictionary data."""
        instance = cls(
            id=UUID(data["id"]),
            name=data["name"],
            type=data["type"],
            file_location=Path(data["file_location"]),
            project_id=data["project_id"],
            size=data.get("size", 0),
            uploaded_at=datetime.fromisoformat(data.get("uploaded_at", datetime.now().isoformat()))
        )
        instance.created_time = datetime.fromisoformat(data.get("created_time", instance.uploaded_at.isoformat()))
        instance.updated_time = datetime.fromisoformat(data.get("updated_time", instance.uploaded_at.isoformat()))
        return instance

    @classmethod
    def create_from_upload(cls, file, project_id: str, upload_dir: Path) -> 'ProjectFile':
        """
        Create a new ProjectFile instance from an uploaded file.
        
        Args:
            file: The uploaded file object
            project_id: The ID of the project this file belongs to
            upload_dir: The directory where files should be stored
            
        Returns:
            ProjectFile: A new instance with the uploaded file's data
        """
        # Generate unique ID and secure filename
        file_id = UUID(str(uuid4()))
        filename = secure_filename(file.filename)
        file_path = upload_dir / f"{file_id}_{filename}"
        
        # Calculate file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        # Save the file
        file.save(file_path)
        
        # Create instance
        instance = cls(
            id=file_id,
            name=filename,
            type=Path(filename).suffix[1:],  # Remove the dot from extension
            file_location=file_path,
            project_id=project_id,
            size=file_size,
            uploaded_at=datetime.now()
        )
        
        # Save metadata
        instance.save()
        
        return instance
