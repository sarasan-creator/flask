"""
User models for authentication
"""
import os
import json
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

class User(UserMixin):
    """User model for authentication"""
    
    def __init__(self, id, username, email, password_hash=None):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
    
    def set_password(self, password):
        """Set password hash"""
        # Use pbkdf2 method instead of the default to avoid scrypt dependency issues
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')
    
    def check_password(self, password):
        """Check password against hash"""
        return check_password_hash(self.password_hash, password)
    
    @classmethod
    def get(cls, user_id):
        """Get user by ID"""
        users = UserManager().get_users()
        user_data = users.get(user_id)
        if user_data:
            return cls(
                id=user_id,
                username=user_data.get('username'),
                email=user_data.get('email'),
                password_hash=user_data.get('password_hash')
            )
        return None
    
    @classmethod
    def get_by_username(cls, username):
        """Get user by username"""
        users = UserManager().get_users()
        for user_id, user_data in users.items():
            if user_data.get('username') == username:
                return cls(
                    id=user_id,
                    username=user_data.get('username'),
                    email=user_data.get('email'),
                    password_hash=user_data.get('password_hash')
                )
        return None
    
    @classmethod
    def get_by_email(cls, email):
        """Get user by email"""
        users = UserManager().get_users()
        for user_id, user_data in users.items():
            if user_data.get('email') == email:
                return cls(
                    id=user_id,
                    username=user_data.get('username'),
                    email=user_data.get('email'),
                    password_hash=user_data.get('password_hash')
                )
        return None


class UserManager:
    """Manages user data storage and retrieval"""
    
    def __init__(self, data_dir='data'):
        """Initialize user manager"""
        self.data_dir = Path(data_dir)
        self.users_file = self.data_dir / 'users.json'
        
        # Create data directory if it doesn't exist
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Initialize with empty users if file doesn't exist
        if not self.users_file.exists():
            self._save_users({})
    
    def create_user(self, username, email, password):
        """Create a new user
        
        Args:
            username (str): Username
            email (str): Email address
            password (str): Plain text password
            
        Returns:
            User: New user object or None if username/email already exists
        """
        # Check if username or email already exists
        if User.get_by_username(username) or User.get_by_email(email):
            return None
        
        # Generate a unique user ID
        users = self.get_users()
        if users:
            user_id = str(max(int(uid) for uid in users.keys()) + 1)
        else:
            user_id = '1'
        
        # Create new user
        user = User(id=user_id, username=username, email=email)
        user.set_password(password)
        
        # Save user to file
        users[user_id] = {
            'username': username,
            'email': email,
            'password_hash': user.password_hash
        }
        self._save_users(users)
        
        return user
    
    def get_users(self):
        """Get all users
        
        Returns:
            dict: Dictionary of users
        """
        if not self.users_file.exists():
            return {}
        
        with open(self.users_file, 'r') as f:
            return json.load(f)
    
    def _save_users(self, users):
        """Save users to file
        
        Args:
            users (dict): Dictionary of users
        """
        with open(self.users_file, 'w') as f:
            json.dump(users, f, indent=2)
