"""
Playlist Generator Module - Creates personalized playlists from relevant podcast segments
"""
import os
import json
from pathlib import Path
from datetime import datetime

class PlaylistGenerator:
    """Handles generation of personalized playlists from relevant podcast segments"""
    
    def __init__(self, playlists_dir='data/playlists'):
        """Initialize playlist generator
        
        Args:
            playlists_dir (str): Directory to store playlists
        """
        self.playlists_dir = Path(playlists_dir)
        
        # Create playlists directory if it doesn't exist
        os.makedirs(self.playlists_dir, exist_ok=True)
    
    def generate_playlist(self, processed_episodes, max_duration=3600):
        """Generate a personalized playlist from processed episodes
        
        Args:
            processed_episodes (list): List of processed episodes with relevant segments
            max_duration (int): Maximum playlist duration in seconds (default: 1 hour)
            
        Returns:
            dict: Playlist with metadata and segments
        """
        # Flatten all segments from all episodes
        all_segments = []
        for episode in processed_episodes:
            for segment in episode.get('segments', []):
                # Add episode metadata to segment
                segment_with_metadata = segment.copy()
                segment_with_metadata.update({
                    'episode_title': episode.get('title', ''),
                    'podcast_title': episode.get('podcast', ''),
                    'podcast_id': episode.get('podcast_id', ''),
                    'episode_id': episode.get('episode_id', ''),
                    'image': episode.get('image', '')
                })
                all_segments.append(segment_with_metadata)
        
        # Sort segments by relevance score (highest first)
        all_segments.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
        
        # Select segments up to max_duration
        selected_segments = []
        current_duration = 0
        
        for segment in all_segments:
            segment_duration = segment.get('end', 0) - segment.get('start', 0)
            
            if current_duration + segment_duration <= max_duration:
                selected_segments.append(segment)
                current_duration += segment_duration
            
            if current_duration >= max_duration:
                break
        
        # Create playlist
        playlist = {
            'id': self._generate_id(),
            'title': f"Personalized Digest - {datetime.now().strftime('%Y-%m-%d')}",
            'created_at': datetime.now().isoformat(),
            'duration': current_duration,
            'segments_count': len(selected_segments),
            'segments': selected_segments
        }
        
        # Save playlist
        self._save_playlist(playlist)
        
        return playlist
    
    def get_playlist(self, playlist_id):
        """Get a playlist by ID
        
        Args:
            playlist_id (str): Playlist ID
            
        Returns:
            dict: Playlist or None if not found
        """
        playlist_path = self.playlists_dir / f"{playlist_id}.json"
        
        if playlist_path.exists():
            return self._load_playlist(playlist_path)
        
        return None
    
    def get_recent_playlists(self, limit=5):
        """Get recent playlists
        
        Args:
            limit (int): Maximum number of playlists to return
            
        Returns:
            list: List of playlist dictionaries
        """
        # Get all playlist files
        playlist_files = list(self.playlists_dir.glob('*.json'))
        
        # Sort by modification time (newest first)
        playlist_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        # Load playlists
        playlists = []
        for file_path in playlist_files[:limit]:
            playlist = self._load_playlist(file_path)
            if playlist:
                playlists.append(playlist)
        
        return playlists
    
    def _generate_id(self):
        """Generate a unique ID for a playlist
        
        Returns:
            str: Unique ID
        """
        import uuid
        return f"playlist_{uuid.uuid4().hex[:8]}"
    
    def _save_playlist(self, playlist):
        """Save playlist to file
        
        Args:
            playlist (dict): Playlist dictionary
        """
        playlist_path = self.playlists_dir / f"{playlist['id']}.json"
        
        with open(playlist_path, 'w') as f:
            json.dump(playlist, f, indent=2)
    
    def _load_playlist(self, path):
        """Load playlist from file
        
        Args:
            path (Path): Path to playlist file
            
        Returns:
            dict: Playlist dictionary
        """
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading playlist: {e}")
            return None
