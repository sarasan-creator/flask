"""
User Preferences Module - Manages user topic and speaker preferences
"""
import os
import json
from pathlib import Path
from flask_login import current_user

class UserPreferences:
    """Handles user preference management for podcast content filtering"""
    
    def __init__(self, data_dir='data'):
        """Initialize user preferences manager"""
        self.data_dir = Path(data_dir)
        self.prefs_dir = self.data_dir / 'preferences'
        
        # Create data directories if they don't exist
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.prefs_dir, exist_ok=True)
        
        # Legacy support for old preferences file
        self.legacy_prefs_file = self.data_dir / 'user_preferences.json'
    
    def _get_user_prefs_file(self, user_id=None):
        """Get the preferences file path for a specific user
        
        Args:
            user_id (str, optional): User ID. If None, uses current_user if authenticated
                                    or falls back to legacy file
        
        Returns:
            Path: Path to the user's preferences file
        """
        if user_id:
            return self.prefs_dir / f'user_{user_id}_preferences.json'
        elif current_user and current_user.is_authenticated:
            return self.prefs_dir / f'user_{current_user.id}_preferences.json'
        else:
            # Fall back to legacy file for non-authenticated users
            return self.legacy_prefs_file
    
    def save_preferences(self, topics, speakers, user_id=None):
        """Save user preferences to file
        
        Args:
            topics (list): List of preferred topics
            speakers (list): List of preferred speakers
            user_id (str, optional): User ID to save preferences for
        """
        preferences = {
            'topics': topics,
            'speakers': speakers
        }
        self._save_to_file(preferences, user_id)
    
    def get_preferences(self, user_id=None):
        """Get current user preferences
        
        Args:
            user_id (str, optional): User ID to get preferences for
            
        Returns:
            tuple: (topics, speakers) lists
        """
        preferences = self._load_from_file(user_id)
        return preferences.get('topics', []), preferences.get('speakers', [])
    
    def add_topic(self, topic, user_id=None):
        """Add a single topic to preferences
        
        Args:
            topic (str): Topic to add
            user_id (str, optional): User ID to add topic for
        """
        preferences = self._load_from_file(user_id)
        if topic not in preferences['topics']:
            preferences['topics'].append(topic)
            self._save_to_file(preferences, user_id)
    
    def add_speaker(self, speaker, user_id=None):
        """Add a single speaker to preferences
        
        Args:
            speaker (str): Speaker to add
            user_id (str, optional): User ID to add speaker for
        """
        preferences = self._load_from_file(user_id)
        if speaker not in preferences['speakers']:
            preferences['speakers'].append(speaker)
            self._save_to_file(preferences, user_id)
    
    def remove_topic(self, topic, user_id=None):
        """Remove a topic from preferences
        
        Args:
            topic (str): Topic to remove
            user_id (str, optional): User ID to remove topic for
        """
        preferences = self._load_from_file(user_id)
        if topic in preferences['topics']:
            preferences['topics'].remove(topic)
            self._save_to_file(preferences, user_id)
    
    def remove_speaker(self, speaker, user_id=None):
        """Remove a speaker from preferences
        
        Args:
            speaker (str): Speaker to remove
            user_id (str, optional): User ID to remove speaker for
        """
        preferences = self._load_from_file(user_id)
        if speaker in preferences['speakers']:
            preferences['speakers'].remove(speaker)
            self._save_to_file(preferences, user_id)
    
    def _save_to_file(self, preferences, user_id=None):
        """Save preferences to JSON file
        
        Args:
            preferences (dict): Preferences dictionary
            user_id (str, optional): User ID to save preferences for
        """
        prefs_file = self._get_user_prefs_file(user_id)
        with open(prefs_file, 'w') as f:
            json.dump(preferences, f, indent=2)
    
    def _load_from_file(self, user_id=None):
        """Load preferences from JSON file
        
        Args:
            user_id (str, optional): User ID to load preferences for
            
        Returns:
            dict: Preferences dictionary
        """
        prefs_file = self._get_user_prefs_file(user_id)
        
        if not prefs_file.exists():
            # If user-specific file doesn't exist but we're authenticated,
            # try to migrate from legacy file
            if current_user and current_user.is_authenticated and prefs_file != self.legacy_prefs_file and self.legacy_prefs_file.exists():
                try:
                    with open(self.legacy_prefs_file, 'r') as f:
                        legacy_prefs = json.load(f)
                    self._save_to_file(legacy_prefs, user_id)
                    return legacy_prefs
                except:
                    pass
            return {'topics': [], 'speakers': []}
        
        with open(prefs_file, 'r') as f:
            return json.load(f)
