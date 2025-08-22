# Personalized Podcast Digest

A smart application that creates personalized podcast playlists based on user preferences.

## Problem
People have limited time but podcasts are long. Current "AI summaries" are generic and don't allow personal preference filtering.

## Solution
- User selects favorite topics + speakers
- App fetches episodes, transcribes, summarizes, and highlights only relevant sections
- Generates a playlist with just those segments tailored to the individual's preferences

## Features
- Topic and speaker preference selection
- Podcast episode fetching
- Audio transcription
- Smart summarization and segment extraction
- Personalized playlist generation

## Setup
1. Install dependencies:
```
pip install -r requirements.txt
```

2. Run the application:
```
python app.py
```

## Project Structure
- `app.py`: Main application entry point
- `podcast_fetcher.py`: Handles fetching podcast episodes
- `transcriber.py`: Transcribes audio to text
- `summarizer.py`: Summarizes and extracts relevant segments
- `playlist_generator.py`: Creates personalized playlists
- `user_preferences.py`: Manages user preferences
- `ui/`: User interface components
