from typing import TypeVar, Type, Optional
from pydantic import BaseModel
import json
from pathlib import Path
import os
from enum import Enum

T = TypeVar('T', bound='BaseSchema')

class TypeHint(str, Enum):
    """Enum of all supported type hints."""
    SUMMARY = "#summary"
    TASK_LIST = "#tasklist"
    QUIZ = "#quiz"
    FLASH_CARDS = "#flashcards"
    
    @classmethod
    def from_text(cls, text: str) -> Optional['TypeHint']:
        """Convert text to TypeHint enum, case-insensitive."""
        text = text.lower()
        for hint in cls:
            if hint.value.lower() == text:
                return hint
        return None

class BaseSchema(BaseModel):
    """Base class for all schema models with save/load functionality."""
    
    @classmethod
    def get_storage_dir(cls) -> Path:
        """Get the storage directory for this model type."""
        # Create a 'data' directory in the project root if it doesn't exist
        base_dir = Path(__file__).parent.parent.parent / 'data'
        model_dir = base_dir / cls.__name__.lower()
        model_dir.mkdir(parents=True, exist_ok=True)
        return model_dir
    
    def save(self, filename: Optional[str] = None) -> Path:
        """
        Save the model to a JSON file.
        
        Args:
            filename (str, optional): Name of the file. If not provided, will use a generated name.
            
        Returns:
            Path: Path to the saved file
        """
        storage_dir = self.get_storage_dir()
        
        if not filename:
            # Generate filename based on model type and timestamp
            from datetime import datetime
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{self.__class__.__name__.lower()}_{timestamp}.json"
        
        # Ensure filename has .json extension
        if not filename.endswith('.json'):
            filename += '.json'
            
        file_path = storage_dir / filename
        
        # Save to file
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(self.model_dump(), f, indent=2)
            
        return file_path
    
    @classmethod
    def load(cls: Type[T], filename: str) -> T:
        """
        Load a model from a JSON file.
        
        Args:
            filename (str): Name of the file to load
            
        Returns:
            T: Loaded model instance
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file contains invalid data
        """
        storage_dir = cls.get_storage_dir()
        file_path = storage_dir / filename
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
            
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return cls.model_validate(data)
        except Exception as e:
            raise ValueError(f"Error loading model from {file_path}: {str(e)}")
    
    @classmethod
    def list_saved(cls) -> list[str]:
        """
        List all saved files for this model type.
        
        Returns:
            list[str]: List of filenames
        """
        storage_dir = cls.get_storage_dir()
        return [f.name for f in storage_dir.glob('*.json')] 