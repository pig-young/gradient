from uuid import UUID, uuid4
from typing import List, Optional, Dict
from .project import Project
from .types import SubscriptionType
import hashlib
import os
import json
from pathlib import Path

class User:
    """Represents a user with projects and subscription level."""
    
    def __init__(self, id: UUID, name: str, email: str, password: str, subscription: SubscriptionType):
        """
        Args:
            id: Unique identifier
            name: User's name
            email: User's email address
            password: Encrypted password hash
            subscription: User's subscription level
        """
        self.id = id
        self.name = name
        self.email = email
        self.password = password  # This should be stored as an encrypted hash
        self.projects: List[Project] = []
        self.subscription = subscription

    def to_dict(self) -> dict:
        """Convert user to dictionary for JSON serialization."""
        return {
            "id": str(self.id),
            "name": self.name,
            "email": self.email,
            "password": self.password,  # This should already be encrypted
            "projects": [project.to_dict() for project in self.projects],
            "subscription": self.subscription.value
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'User':
        """Create User instance from dictionary data."""
        instance = cls(
            id=UUID(data["id"]),
            name=data["name"],
            email=data["email"],
            password=data["password"],
            subscription=SubscriptionType(data["subscription"])
        )
        # Note: Projects are now loaded separately by ProjectManager
        return instance

class UserManager:
    """Manages user operations including authentication and persistence."""
    
    def __init__(self, db_path: str = "data/users.json"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._load_users()

    def _load_users(self) -> None:
        """Load users from the database file."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                self.users = {data['email']: User.from_dict(data) 
                            for data in json.load(f)}
        else:
            self.users = {}
            self._save_users()

    def _save_users(self) -> None:
        """Save users to the database file."""
        with open(self.db_path, 'w') as f:
            json.dump([user.to_dict() for user in self.users.values()], f, indent=2)

    def _hash_password(self, password: str) -> str:
        """Hash a password using SHA-256 with a salt."""
        salt = os.urandom(32)
        key = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            100000
        )
        return salt.hex() + key.hex()

    def _verify_password(self, stored_password: str, provided_password: str) -> bool:
        """Verify a password against its hash."""
        salt = bytes.fromhex(stored_password[:64])
        stored_key = bytes.fromhex(stored_password[64:])
        key = hashlib.pbkdf2_hmac(
            'sha256',
            provided_password.encode('utf-8'),
            salt,
            100000
        )
        return key == stored_key

    def create_user(self, email: str, password: str, name: str) -> Optional[User]:
        """Create a new user if the email doesn't exist."""
        if email in self.users:
            return None
            
        user = User(
            id=uuid4(),
            name=name,
            email=email,
            password=self._hash_password(password),
            subscription=SubscriptionType.FREE
        )
        self.users[email] = user
        self._save_users()
        return user

    def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate a user with email and password."""
        user = self.users.get(email)
        if user and self._verify_password(user.password, password):
            return user
        return None

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get a user by their ID."""
        try:
            return next(user for user in self.users.values() 
                       if str(user.id) == user_id)
        except StopIteration:
            return None
