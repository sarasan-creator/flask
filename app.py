#!/usr/bin/env python3
"""
Personalized Podcast Digest - Main Application
"""
import os
import json
import tempfile
from flask import Flask, render_template, request, redirect, url_for, jsonify, session, send_file, Response, flash
from dotenv import load_dotenv
from flask_login import LoginManager, login_user, logout_user, login_required, current_user

# Load environment variables
load_dotenv()

# Import application modules
from user_preferences import UserPreferences
from podcast_fetcher import PodcastFetcher
from transcriber import Transcriber
from summarizer import Summarizer
from playlist_generator import PlaylistGenerator
from models import User, UserManager

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# User loader function for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return User.get(user_id)

# Initialize components
user_prefs = UserPreferences()
podcast_fetcher = PodcastFetcher()
transcriber = Transcriber()
summarizer = Summarizer()
playlist_generator = PlaylistGenerator()
user_manager = UserManager()

@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = 'remember' in request.form
        
        user = User.get_by_username(username)
        
        if user and user.check_password(password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Handle user registration"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Validate input
        if not username or not email or not password:
            flash('All fields are required', 'danger')
            return render_template('register.html')
            
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('register.html')
            
        # Check if username or email already exists
        if User.get_by_username(username):
            flash('Username already exists', 'danger')
            return render_template('register.html')
            
        if User.get_by_email(email):
            flash('Email already exists', 'danger')
            return render_template('register.html')
        
        # Create new user
        user = user_manager.create_user(username, email, password)
        if user:
            # Log in the user automatically
            login_user(user)
            flash('Registration successful! Welcome to Personalized Podcast Digest.', 'success')
            
            # Initialize user preferences
            user_prefs_dir = os.path.join('data', 'preferences')
            user_prefs_path = os.path.join(user_prefs_dir, f'user_{user.id}_preferences.json')
            
            # Create empty preferences file if it doesn't exist
            if not os.path.exists(user_prefs_path):
                with open(user_prefs_path, 'w') as f:
                    json.dump({"topics": [], "speakers": []}, f)
            
            return redirect(url_for('index'))
        else:
            flash('An error occurred during registration', 'danger')
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    """Handle user logout"""
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

@app.route('/preferences', methods=['GET', 'POST'])
@login_required
def preferences():
    """Handle user preferences"""
    if request.method == 'POST':
        topics = request.form.getlist('topics')
        speakers = request.form.getlist('speakers')
        
        # Save preferences for current user
        user_prefs.save_preferences(topics, speakers, current_user.id)
        
        return redirect(url_for('playlist'))
    
    # Get current user's preferences
    topics, speakers = user_prefs.get_preferences(current_user.id if current_user.is_authenticated else None)
    
    return render_template('preferences.html', topics=topics, speakers=speakers)

@app.route('/playlist')
@login_required
def playlist():
    """Generate and display personalized playlist"""
    # Get user preferences
    topics, speakers = user_prefs.get_preferences(current_user.id)
    
    # Check if navigating from podcast view
    selected_podcast = session.get('selected_podcast')
    selected_speaker = session.get('selected_speaker')
    force_refresh = False
    
    # Clear the session variables after retrieving them
    if selected_podcast:
        force_refresh = True
        session.pop('selected_podcast', None)
        
    if selected_speaker:
        force_refresh = True
        session.pop('selected_speaker', None)
        
    if not topics and not speakers and not selected_podcast and not selected_speaker:
        flash('Please set your preferences first to generate a personalized playlist', 'info')
        return redirect(url_for('preferences'))
    
    # Check if we have a cached playlist for this user
    user_playlist_dir = os.path.join('data', 'playlists')
    os.makedirs(user_playlist_dir, exist_ok=True)
    playlist_cache_path = os.path.join(user_playlist_dir, f'user_{current_user.id}_playlist.json')
    
    if os.path.exists(playlist_cache_path) and not force_refresh:
        try:
            with open(playlist_cache_path, 'r') as f:
                playlist = json.load(f)
                return render_template('playlist.html', playlist=playlist)
        except Exception as e:
            print(f"Error loading cached playlist: {e}")
    
    # If no cache or error, generate new playlist
    # Fetch podcast episodes based on preferences
    episodes = []
    
    # If we have a selected podcast, fetch episodes just for that podcast
    if selected_podcast:
        podcast_episodes = podcast_fetcher.fetch_podcast_episodes(selected_podcast)
        if podcast_episodes:
            episodes.extend(podcast_episodes)
    else:
        episodes = podcast_fetcher.fetch_episodes(topics)
    
    # Handle selected speaker if available
    if selected_speaker and selected_speaker not in speakers:
        speakers.append(selected_speaker)
        print(f"Added selected speaker {selected_speaker} to filter criteria")
        
    # Process episodes
    processed_episodes = []
    try:
        for episode in episodes:
            # Skip episodes with missing audio URL
            if not episode.get('audio_url'):
                print(f"Skipping episode without audio URL: {episode.get('title')}")
                continue
                
            # Transcribe episode
            transcript = transcriber.transcribe(episode['audio_url'])
            
            # Summarize and extract relevant segments
            segments = summarizer.extract_segments(transcript, topics, speakers)
            
            if segments:
                # Add relevant segments to processed episodes
                processed_episodes.append({
                    'title': episode['title'],
                    'podcast': episode['podcast'],
                    'image': episode.get('image', ''),
                    'podcast_id': episode.get('podcast_id', ''),
                    'episode_id': episode.get('id', ''),
                    'segments': segments
                })
    except Exception as e:
        print(f"Error processing episodes: {e}")
        # Show error message to user
        flash(f"Error processing podcast episodes. Please try again later.", "danger")
    
    # Generate playlist
    playlist = playlist_generator.generate_playlist(processed_episodes)
    
    # Enhance artwork for each segment
    for segment in playlist.get('segments', []):
        if segment.get('podcast_title'):
            enhanced_artwork = podcast_fetcher.get_enhanced_artwork(podcast_title=segment.get('podcast_title'))
            if enhanced_artwork:
                segment['image'] = enhanced_artwork
    
    # Cache the playlist for this user
    try:
        with open(playlist_cache_path, 'w') as f:
            json.dump(playlist, f)
    except Exception as e:
        print(f"Error caching playlist: {e}")
    
    return render_template('playlist.html', playlist=playlist)

@app.route('/api/podcasts', methods=['GET'])
def api_podcasts():
    """API endpoint to get podcasts"""
    query = request.args.get('query', '')
    podcasts = podcast_fetcher.search_podcasts(query)
    return jsonify(podcasts)

@app.route('/api/speakers', methods=['GET'])
def api_speakers():
    """API endpoint to get speakers from a podcast"""
    podcast_id = request.args.get('podcast_id', '')
    speakers = podcast_fetcher.get_speakers(podcast_id)
    return jsonify(speakers)

@app.route('/api/recommendations', methods=['GET'])
def api_recommendations():
    """API endpoint to get podcast and speaker recommendations based on a topic"""
    topic = request.args.get('topic', '')
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
        
    # Get recommended podcasts
    podcasts = podcast_fetcher.recommend_podcasts_by_topic(topic, limit=5)
    
    # Get recommended speakers
    speakers = podcast_fetcher.recommend_speakers_by_topic(topic, limit=10)
    
    return jsonify({
        'podcasts': podcasts,
        'speakers': speakers
    })

@app.route('/view_podcast/<podcast_id>')
@login_required
def view_podcast(podcast_id):
    """View podcast segments and navigate to playlist"""
    # Get user preferences
    topics, speakers = user_prefs.get_preferences(current_user.id)
    
    # Add the podcast_id to session for playlist to use
    session['selected_podcast'] = podcast_id
    flash('Navigate to segments from this podcast', 'info')
    
    # Redirect to the playlist page
    return redirect(url_for('playlist'))

@app.route('/view_speaker/<speaker_name>')
@login_required
def view_speaker(speaker_name):
    """View speaker segments and navigate to playlist"""
    # Get user preferences
    topics, speakers = user_prefs.get_preferences(current_user.id)
    
    # Update preferences to include this speaker if not already included
    if speaker_name not in speakers:
        speakers.append(speaker_name)
        user_prefs.save_preferences(topics, speakers, current_user.id)
    
    # Add the speaker to session for playlist to use
    session['selected_speaker'] = speaker_name
    flash(f'Showing segments featuring {speaker_name}', 'info')
    
    # Redirect to the playlist page
    return redirect(url_for('playlist'))

@app.route('/audio/segment/<podcast_id>/<episode_id>/<int:segment_id>')
@login_required
def audio_segment(podcast_id, episode_id, segment_id):
    """Serve audio segment"""
    # Get the cached playlist for this user
    user_playlist_dir = os.path.join('data', 'playlists')
    playlist_cache_path = os.path.join(user_playlist_dir, f'user_{current_user.id}_playlist.json')
    
    if not os.path.exists(playlist_cache_path):
        return jsonify({'error': 'Playlist not found'}), 404
    
    try:
        with open(playlist_cache_path, 'r') as f:
            playlist = json.load(f)
        
        # Find the segment in the playlist
        segment = None
        # Check if playlist has segments array directly
        if 'segments' in playlist and isinstance(playlist['segments'], list):
            if 0 <= segment_id < len(playlist['segments']):
                segment = playlist['segments'][segment_id]
        # Legacy format: playlist contains array of items with segments
        else:
            for item in playlist:
                if isinstance(item, dict) and item.get('podcast_id') == podcast_id and item.get('episode_id') == episode_id:
                    if 'segments' in item and 0 <= segment_id < len(item['segments']):
                        segment = item['segments'][segment_id]
                        break
        
        if not segment:
            return jsonify({'error': 'Segment not found'}), 404
        
        # Get the audio file or URL
        audio_url = segment.get('audio_url', None)
        
        # If no explicit audio_url is set, try to construct one based on podcast and episode IDs
        if not audio_url and segment.get('podcast_id') and segment.get('episode_id'):
            # Try to find an audio URL from episode data
            audio_url = f"https://example.com/api/audio/{segment.get('podcast_id')}/{segment.get('episode_id')}"
            
        if not audio_url:
            return jsonify({'error': 'Audio URL not found'}), 404
        
        # In a real implementation, we would:
        # 1. Download the full episode audio if not cached
        # 2. Extract the segment based on start and end times
        # 3. Serve the segment audio file
        
        # For this prototype, we'll simulate by returning a placeholder audio file or the original
        # Ensure segments directory exists
        segments_dir = os.path.join('data', 'segments')
        os.makedirs(segments_dir, exist_ok=True)
        
        # Check if we have a cached audio file for this segment
        segment_audio_path = os.path.join(segments_dir, f"{podcast_id}_{episode_id}_{segment_id}.mp3")
        
        if os.path.exists(segment_audio_path):
            return send_file(segment_audio_path, mimetype='audio/mpeg')
        else:
            # In a real implementation, we would extract the segment here
            # For now, redirect to the original audio URL if available
            if audio_url.startswith(('http://', 'https://')):
                return redirect(audio_url)
            else:
                # Return a 404 if no audio is available
                return jsonify({'error': 'Audio file not available'}), 404
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/playlist/refresh', methods=['POST'])
@login_required
def refresh_playlist():
    """Force refresh the playlist for the current user"""
    # Delete the cached playlist for this user
    user_playlist_dir = os.path.join('data', 'playlists')
    playlist_cache_path = os.path.join(user_playlist_dir, f'user_{current_user.id}_playlist.json')
    
    if os.path.exists(playlist_cache_path):
        os.remove(playlist_cache_path)
    
    flash('Your playlist has been refreshed', 'success')
    # Redirect to the playlist page to regenerate
    return redirect(url_for('playlist'))

if __name__ == '__main__':
    # Create necessary directories if they don't exist
    os.makedirs('data', exist_ok=True)
    os.makedirs('data/transcripts', exist_ok=True)
    os.makedirs('data/segments', exist_ok=True)
    os.makedirs('data/audio', exist_ok=True)
    os.makedirs('data/preferences', exist_ok=True)
    os.makedirs('data/playlists', exist_ok=True)
    
    # Run the Flask app
    app.run(debug=True, host='0.0.0.0', port=5003)
