import json
from typing import Optional
import uuid
import hashlib
import secrets
import logging
from datetime import datetime
import re

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

DB_FILE = 'db.json'

class Database:
    def __init__(self, db_file=DB_FILE):
        self.db_file = db_file
        self.data = self._load_db()
        if 'users' not in self.data:
            self.data['users'] = []
            self.save()
        self._migrate_existing_projects()

    def _migrate_existing_projects(self):
        """Add slugs to existing projects that don't have them."""
        logger.info("Checking for projects that need slug migration")
        for user in self.data.get('users', []):
            for project in user.get('projects', []):
                if 'slug' not in project:
                    logger.info(f"Adding slug to project: {project.get('name')}")
                    project['slug'] = self._generate_slug(project.get('name', ''), user['id'])
        self.save()

    def _load_db(self):
        try:
            with open(self.db_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.info(f"Database file {self.db_file} not found, creating new database")
            return {'users': []}
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding database file: {e}")
            return {'users': []}

    def save(self):
        try:
            with open(self.db_file, 'w') as f:
                json.dump(self.data, f, indent=2)
            logger.debug(f"Database saved successfully to {self.db_file}")
        except Exception as e:
            logger.error(f"Error saving database: {e}")
            raise

    def _generate_slug(self, name: str, user_id: str) -> str:
        # Convert to lowercase and replace spaces with hyphens
        base_slug = re.sub(r'[^a-z0-9]+', '-', name.lower())
        # Remove leading/trailing hyphens
        base_slug = base_slug.strip('-')
        
        # Check if slug already exists for this user
        user = self.get_user_by_id(user_id)
        if not user:
            return base_slug
            
        existing_slugs = [p.get('slug', '') for p in user.get('projects', [])]
        
        # If slug doesn't exist, return it
        if base_slug not in existing_slugs:
            return base_slug
            
        # If slug exists, append a number
        counter = 1
        while f"{base_slug}-{counter}" in existing_slugs:
            counter += 1
            
        return f"{base_slug}-{counter}"

    def _hash_password(self, password: str) -> str:
        salt = secrets.token_hex(16)
        hash_obj = hashlib.sha256((password + salt).encode())
        return f"{salt}${hash_obj.hexdigest()}"

    def _verify_password(self, stored_password: str, provided_password: str) -> bool:
        salt, stored_hash = stored_password.split('$')
        hash_obj = hashlib.sha256((provided_password + salt).encode())
        return hash_obj.hexdigest() == stored_hash

    def create_user(self, email: str, password: str, name: str) -> Optional[dict]:
        logger.debug(f"Attempting to create user with email: {email}")
        
        # Check if email already exists
        if any(user['email'] == email for user in self.data['users']):
            logger.warning(f"Email {email} already exists")
            return None

        try:
            user = {
                'id': str(uuid.uuid4()),
                'name': name,
                'email': email,
                'password': self._hash_password(password),
                'projects': []
            }
            self.data['users'].append(user)
            self.save()
            logger.info(f"Successfully created user with email: {email}")
            return user
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return None

    def create_project(self, user_id: str, name: str) -> Optional[dict]:
        logger.debug(f"Attempting to create project '{name}' for user {user_id}")
        
        user = self.get_user_by_id(user_id)
        if not user:
            logger.warning(f"User {user_id} not found")
            return None

        try:
            # Generate a unique slug for the project
            slug = self._generate_slug(name, user_id)
            
            project = {
                'id': str(uuid.uuid4()),
                'name': name,
                'slug': slug,
                'created_at': datetime.now().isoformat()
            }
            
            # Initialize projects list if it doesn't exist
            if 'projects' not in user:
                user['projects'] = []
                
            user['projects'].append(project)
            self.save()
            logger.info(f"Successfully created project '{name}' with slug '{slug}' for user {user_id}")
            return project
        except Exception as e:
            logger.error(f"Error creating project: {e}")
            return None

    def authenticate_user(self, email: str, password: str) -> Optional[dict]:
        for user in self.data['users']:
            if user['email'] == email and self._verify_password(user['password'], password):
                return user
        return None

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        for user in self.data.get('users', []):
            if user['id'] == user_id:
                return user
        return None

    def get_project_by_id(self, user_id: str, project_id: str) -> Optional[dict]:
        user = self.get_user_by_id(user_id)
        if user:
            for project in user.get('projects', []):
                if project['id'] == project_id:
                    return project
        return None

    def get_project_by_slug(self, user_id: str, slug: str) -> Optional[dict]:
        user = self.get_user_by_id(user_id)
        if user:
            for project in user.get('projects', []):
                if project.get('slug') == slug:
                    return project
        return None

# Example usage
if __name__ == '__main__':
    db = Database()
    user = db.get_user_by_id('1')
    print('User:', user)
    project = db.get_project_by_id('1', '1')
    print('Project:', project) 