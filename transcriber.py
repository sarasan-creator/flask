"""
Transcriber Module - Handles converting podcast audio to text
"""
import os
import json
import requests
import tempfile
from pathlib import Path
from pydub import AudioSegment
import openai

class Transcriber:
    """Handles transcription of podcast audio to text"""
    
    def __init__(self, cache_dir='data/transcripts'):
        """Initialize transcriber
        
        Args:
            cache_dir (str): Directory to cache transcripts
        """
        self.cache_dir = Path(cache_dir)
        self.api_key = os.getenv('OPENAI_API_KEY')
        
        # Create cache directory if it doesn't exist
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Set OpenAI API key if available
        if self.api_key:
            openai.api_key = self.api_key
    
    def transcribe(self, audio_url):
        """Transcribe podcast audio to text
        
        Args:
            audio_url (str): URL to podcast audio file
            
        Returns:
            dict: Transcript with segments and metadata
        """
        # Generate a unique ID for the audio file
        audio_id = self._generate_id(audio_url)
        transcript_path = self.cache_dir / f"{audio_id}.json"
        
        # Check if we already have a cached transcript
        if transcript_path.exists():
            return self._load_transcript(transcript_path)
        
        # If no API key, return a placeholder transcript
        if not self.api_key:
            return self._generate_placeholder_transcript(audio_url)
        
        try:
            # Download the audio file
            audio_file = self._download_audio(audio_url)
            
            # Process the audio file in chunks if it's large
            transcript = self._process_audio_file(audio_file)
            
            # Save the transcript to cache
            self._save_transcript(transcript_path, transcript)
            
            return transcript
        
        except Exception as e:
            print(f"Error transcribing audio: {e}")
            return self._generate_placeholder_transcript(audio_url)
    
    def _generate_id(self, audio_url):
        """Generate a unique ID for an audio URL
        
        Args:
            audio_url (str): URL to podcast audio file
            
        Returns:
            str: Unique ID
        """
        import hashlib
        return hashlib.md5(audio_url.encode()).hexdigest()
    
    def _download_audio(self, audio_url):
        """Download audio file from URL
        
        Args:
            audio_url (str): URL to podcast audio file
            
        Returns:
            str: Path to downloaded audio file
        """
        try:
            # Create a temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
            temp_file.close()
            
            # Download the file
            response = requests.get(audio_url, stream=True)
            with open(temp_file.name, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            return temp_file.name
        
        except Exception as e:
            print(f"Error downloading audio: {e}")
            raise
    
    def _process_audio_file(self, audio_file):
        """Process audio file for transcription
        
        Args:
            audio_file (str): Path to audio file
            
        Returns:
            dict: Transcript with segments and metadata
        """
        try:
            # Load audio file
            audio = AudioSegment.from_file(audio_file)
            
            # If audio is longer than 10 minutes, split it into chunks
            if len(audio) > 10 * 60 * 1000:  # 10 minutes in milliseconds
                return self._process_long_audio(audio)
            
            # For shorter audio, process it directly
            return self._transcribe_audio_segment(audio_file)
        
        finally:
            # Clean up the temporary file
            if os.path.exists(audio_file):
                os.remove(audio_file)
    
    def _process_long_audio(self, audio):
        """Process long audio by splitting into chunks
        
        Args:
            audio (AudioSegment): Audio to process
            
        Returns:
            dict: Combined transcript
        """
        chunk_length = 10 * 60 * 1000  # 10 minutes in milliseconds
        chunks = []
        
        # Split audio into 10-minute chunks
        for i in range(0, len(audio), chunk_length):
            chunk = audio[i:i + chunk_length]
            
            # Save chunk to temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
            temp_file.close()
            chunk.export(temp_file.name, format="mp3")
            
            # Transcribe chunk
            chunk_transcript = self._transcribe_audio_segment(temp_file.name)
            chunks.append(chunk_transcript)
            
            # Clean up temporary file
            os.remove(temp_file.name)
        
        # Combine chunks into a single transcript
        return self._combine_transcripts(chunks)
    
    def _transcribe_audio_segment(self, audio_file):
        """Transcribe an audio segment using OpenAI's API
        
        Args:
            audio_file (str): Path to audio file
            
        Returns:
            dict: Transcript with segments and metadata
        """
        try:
            with open(audio_file, "rb") as file:
                # Call OpenAI's transcription API
                response = openai.Audio.transcribe(
                    model="whisper-1",
                    file=file,
                    response_format="verbose_json"
                )
            
            # Process the response into our transcript format
            segments = []
            for segment in response.get("segments", []):
                segments.append({
                    "start": segment.get("start"),
                    "end": segment.get("end"),
                    "text": segment.get("text")
                })
            
            return {
                "text": response.get("text", ""),
                "segments": segments
            }
        
        except Exception as e:
            print(f"Error in OpenAI transcription: {e}")
            return self._generate_placeholder_transcript("")
    
    def _combine_transcripts(self, transcripts):
        """Combine multiple transcripts into one
        
        Args:
            transcripts (list): List of transcript dictionaries
            
        Returns:
            dict: Combined transcript
        """
        combined_text = ""
        combined_segments = []
        
        # Track the current time offset
        time_offset = 0
        
        for transcript in transcripts:
            # Add the text
            combined_text += transcript.get("text", "") + " "
            
            # Adjust segment timestamps and add them
            for segment in transcript.get("segments", []):
                adjusted_segment = {
                    "start": segment.get("start", 0) + time_offset,
                    "end": segment.get("end", 0) + time_offset,
                    "text": segment.get("text", "")
                }
                combined_segments.append(adjusted_segment)
            
            # Update time offset for the next chunk
            if combined_segments:
                time_offset = combined_segments[-1].get("end", time_offset)
        
        return {
            "text": combined_text.strip(),
            "segments": combined_segments
        }
    
    def _generate_placeholder_transcript(self, audio_url):
        """Generate a placeholder transcript when API is not available
        
        Args:
            audio_url (str): URL to podcast audio file
            
        Returns:
            dict: Placeholder transcript
        """
        return {
            "text": "This is a placeholder transcript. To get actual transcriptions, please set the OPENAI_API_KEY environment variable.",
            "segments": [
                {
                    "start": 0,
                    "end": 10,
                    "text": "This is a placeholder transcript."
                },
                {
                    "start": 10,
                    "end": 20,
                    "text": "To get actual transcriptions, please set the OPENAI_API_KEY environment variable."
                }
            ],
            "placeholder": True
        }
    
    def _save_transcript(self, path, transcript):
        """Save transcript to file
        
        Args:
            path (Path): Path to save transcript
            transcript (dict): Transcript dictionary
        """
        with open(path, 'w') as f:
            json.dump(transcript, f, indent=2)
    
    def _load_transcript(self, path):
        """Load transcript from file
        
        Args:
            path (Path): Path to transcript file
            
        Returns:
            dict: Transcript dictionary
        """
        with open(path, 'r') as f:
            return json.load(f)
