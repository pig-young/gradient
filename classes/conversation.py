from datetime import datetime
from typing import List, Optional, Tuple
from uuid import UUID
from .file import ProjectFile
from .models.base import TypeHint

class Message:
    """Represents a single message in a conversation between user and AI."""
    
    def __init__(self, 
                 id: UUID,
                 is_from_user: bool,
                 text: str,
                 file_references: List[ProjectFile] = None,
                 prompt_hints: List[TypeHint] = None,
                 timestamp: Optional[datetime] = None):
        """
        Args:
            id: Unique identifier for the message
            is_from_user: True if message is from user, False if from AI
            text: The message content
            file_references: List of ProjectFile objects referenced in the message
            prompt_hints: List of TypeHint enums for structured output
            timestamp: When the message was created (defaults to current time)
        """
        self.id = id
        self.is_from_user = is_from_user
        self.text = text
        self.file_references = file_references or []
        self.prompt_hints = prompt_hints or []
        self.timestamp = timestamp or datetime.now()
        
        # If this is a user message, detect type hints from text
        if self.is_from_user:
            self.prompt_hints = self._detect_type_hints(self.text)

    def _detect_type_hints(self, text: str) -> List[TypeHint]:
        """
        Detect type hints from text without removing them.
        
        Args:
            text: The message text to parse
            
        Returns:
            List of detected TypeHint enums
        """
        words = text.split()
        type_hints = []
        
        for word in words:
            hint = TypeHint.from_text(word)
            if hint:
                type_hints.append(hint)
        
        return type_hints

    def to_dict(self) -> dict:
        """Convert message to dictionary for JSON serialization."""
        return {
            "id": str(self.id),
            "is_from_user": self.is_from_user,
            "text": self.text,
            "file_references": [file.to_dict() for file in self.file_references],
            "prompt_hints": [hint.value for hint in self.prompt_hints],
            "timestamp": self.timestamp.isoformat()
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Message':
        """Create Message instance from dictionary data."""
        return cls(
            id=UUID(data["id"]),
            is_from_user=data["is_from_user"],
            text=data["text"],
            file_references=[ProjectFile.from_dict(f) for f in data["file_references"]],
            prompt_hints=[TypeHint(hint) for hint in data["prompt_hints"]],
            timestamp=datetime.fromisoformat(data["timestamp"])
        )

class Conversation:
    """Represents a conversation between user and AI with message history."""
    
    def __init__(self, id: UUID, title: str = None):
        """
        Args:
            id: Unique identifier for the conversation
            title: Optional title for the conversation
        """
        self.id = id
        self.title = title
        self.messages: List[Message] = []
        self.created_time = datetime.now()
        self.updated_time = datetime.now()

    def add_message(self, message: Message) -> None:
        """Add a new message to the conversation."""
        self.messages.append(message)
        self.updated_time = datetime.now()

    def to_dict(self) -> dict:
        """Convert conversation to dictionary for JSON serialization."""
        return {
            "id": str(self.id),
            "title": self.title,
            "messages": [message.to_dict() for message in self.messages],
            "created_time": self.created_time.isoformat(),
            "updated_time": self.updated_time.isoformat()
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Conversation':
        """Create Conversation instance from dictionary data."""
        conversation = cls(
            id=UUID(data["id"]),
            title=data["title"]
        )
        conversation.messages = [Message.from_dict(m) for m in data["messages"]]
        conversation.created_time = datetime.fromisoformat(data["created_time"])
        conversation.updated_time = datetime.fromisoformat(data["updated_time"])
        return conversation
