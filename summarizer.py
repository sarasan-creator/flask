"""
Summarizer Module - Extracts relevant segments from podcast transcripts
"""
import os
import json
import nltk
import spacy
import numpy as np
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
import openai

# Download NLTK resources if not already downloaded
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

class Summarizer:
    """Handles summarization and extraction of relevant segments from transcripts"""
    
    def __init__(self, cache_dir='data/segments'):
        """Initialize summarizer
        
        Args:
            cache_dir (str): Directory to cache extracted segments
        """
        self.cache_dir = Path(cache_dir)
        self.api_key = os.getenv('OPENAI_API_KEY')
        
        # Create cache directory if it doesn't exist
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Set OpenAI API key if available
        if self.api_key:
            openai.api_key = self.api_key
        
        # Initialize NLP tools
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except:
            # If the model isn't downloaded, use a simple fallback
            self.nlp = None
            print("Spacy model not found. Using simplified NLP processing.")
        
        # Initialize sentiment analysis pipeline if transformers is available
        try:
            self.sentiment_analyzer = pipeline(
                "sentiment-analysis",
                model="distilbert-base-uncased-finetuned-sst-2-english",
                tokenizer="distilbert-base-uncased-finetuned-sst-2-english"
            )
        except:
            self.sentiment_analyzer = None
            print("Transformers models not available. Using simplified sentiment analysis.")
    
    def extract_segments(self, transcript, topics, speakers):
        """Extract relevant segments from transcript based on topics and speakers
        
        Args:
            transcript (dict): Transcript dictionary with text and segments
            topics (list): List of topics to filter by
            speakers (list): List of speakers to filter by
            
        Returns:
            list: List of relevant segments
        """
        # Generate a unique ID for this extraction
        extraction_id = self._generate_id(transcript, topics, speakers)
        cache_path = self.cache_dir / f"{extraction_id}.json"
        
        # Check if we have cached results
        if cache_path.exists():
            return self._load_segments(cache_path)
        
        # If transcript is a placeholder, return empty segments
        if transcript.get('placeholder', False):
            return []
        
        # Extract segments based on available tools
        if self.api_key:
            segments = self._extract_segments_with_openai(transcript, topics, speakers)
        else:
            segments = self._extract_segments_with_local_nlp(transcript, topics, speakers)
        
        # Save segments to cache
        self._save_segments(cache_path, segments)
        
        return segments
    
    def _generate_id(self, transcript, topics, speakers):
        """Generate a unique ID for a segment extraction
        
        Args:
            transcript (dict): Transcript dictionary
            topics (list): List of topics
            speakers (list): List of speakers
            
        Returns:
            str: Unique ID
        """
        import hashlib
        
        # Create a string representation of the inputs
        transcript_text = transcript.get('text', '')[:100]  # Use first 100 chars for efficiency
        topics_str = ','.join(sorted(topics))
        speakers_str = ','.join(sorted(speakers))
        
        combined = f"{transcript_text}|{topics_str}|{speakers_str}"
        
        return hashlib.md5(combined.encode()).hexdigest()
    
    def _extract_segments_with_openai(self, transcript, topics, speakers):
        """Extract relevant segments using OpenAI's API
        
        Args:
            transcript (dict): Transcript dictionary
            topics (list): List of topics to filter by
            speakers (list): List of speakers to filter by
            
        Returns:
            list: List of relevant segments
        """
        try:
            # Prepare the transcript segments
            transcript_segments = transcript.get('segments', [])
            
            # Group segments into larger chunks for processing
            chunks = self._group_segments_into_chunks(transcript_segments)
            
            relevant_segments = []
            
            for chunk in chunks:
                chunk_text = ' '.join([seg['text'] for seg in chunk])
                
                # Create a prompt for OpenAI
                prompt = self._create_relevance_prompt(chunk_text, topics, speakers)
                
                # Call OpenAI API
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are an AI that identifies relevant segments in podcast transcripts based on user preferences."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    max_tokens=500
                )
                
                # Process the response
                result = response.choices[0].message.content.strip()
                
                # If the segment is relevant, add it to the list
                if "RELEVANT" in result:
                    # Extract the summary if provided
                    summary = ""
                    if "SUMMARY:" in result:
                        summary = result.split("SUMMARY:")[1].strip()
                    
                    # Add the segment to the list
                    relevant_segments.append({
                        'start': chunk[0]['start'],
                        'end': chunk[-1]['end'],
                        'text': chunk_text,
                        'summary': summary,
                        'relevance_score': 0.9  # High score for OpenAI-selected segments
                    })
            
            return relevant_segments
        
        except Exception as e:
            print(f"Error extracting segments with OpenAI: {e}")
            return self._extract_segments_with_local_nlp(transcript, topics, speakers)
    
    def _create_relevance_prompt(self, text, topics, speakers):
        """Create a prompt for OpenAI to determine relevance
        
        Args:
            text (str): Text to analyze
            topics (list): List of topics
            speakers (list): List of speakers
            
        Returns:
            str: Prompt for OpenAI
        """
        topics_str = ', '.join(topics) if topics else "any topic"
        speakers_str = ', '.join(speakers) if speakers else "any speaker"
        
        return f"""
        Analyze the following podcast transcript segment and determine if it's relevant to the user's preferences.
        
        USER PREFERENCES:
        - Topics of interest: {topics_str}
        - Speakers of interest: {speakers_str}
        
        TRANSCRIPT SEGMENT:
        {text}
        
        INSTRUCTIONS:
        1. Determine if this segment discusses any of the specified topics or features any of the specified speakers.
        2. If the segment is relevant to the user's preferences, respond with "RELEVANT" followed by a brief explanation.
        3. If the segment is not relevant, respond with "NOT RELEVANT".
        4. If relevant, provide a concise summary of the segment after "SUMMARY:" on a new line.
        
        Your response should be structured as:
        [RELEVANT/NOT RELEVANT]: [Brief explanation]
        SUMMARY: [Concise summary if relevant]
        """
    
    def _extract_segments_with_local_nlp(self, transcript, topics, speakers):
        """Extract relevant segments using local NLP tools
        
        Args:
            transcript (dict): Transcript dictionary
            topics (list): List of topics to filter by
            speakers (list): List of speakers to filter by
            
        Returns:
            list: List of relevant segments
        """
        # Prepare the transcript segments
        transcript_segments = transcript.get('segments', [])
        
        # Group segments into larger chunks for processing
        chunks = self._group_segments_into_chunks(transcript_segments)
        
        relevant_segments = []
        
        # Process each chunk
        for chunk in chunks:
            chunk_text = ' '.join([seg['text'] for seg in chunk])
            
            # Calculate relevance score
            relevance_score = self._calculate_relevance_score(chunk_text, topics, speakers)
            
            # If the relevance score is above threshold, add to relevant segments
            if relevance_score > 0.3:  # Threshold can be adjusted
                # Generate a summary for the chunk
                summary = self._generate_summary(chunk_text)
                
                relevant_segments.append({
                    'start': chunk[0]['start'],
                    'end': chunk[-1]['end'],
                    'text': chunk_text,
                    'summary': summary,
                    'relevance_score': relevance_score
                })
        
        # Sort by relevance score (highest first)
        relevant_segments.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        return relevant_segments
    
    def _group_segments_into_chunks(self, segments, chunk_size=5):
        """Group transcript segments into larger chunks for processing
        
        Args:
            segments (list): List of transcript segments
            chunk_size (int): Number of segments per chunk
            
        Returns:
            list: List of segment chunks
        """
        chunks = []
        for i in range(0, len(segments), chunk_size):
            chunk = segments[i:i + chunk_size]
            chunks.append(chunk)
        
        return chunks
    
    def _calculate_relevance_score(self, text, topics, speakers):
        """Calculate relevance score for a text based on topics and speakers
        
        Args:
            text (str): Text to analyze
            topics (list): List of topics
            speakers (list): List of speakers
            
        Returns:
            float: Relevance score between 0 and 1
        """
        # Initialize scores
        topic_score = 0
        speaker_score = 0
        
        # Calculate topic relevance
        if topics:
            topic_score = self._calculate_topic_relevance(text, topics)
        
        # Calculate speaker relevance
        if speakers:
            speaker_score = self._calculate_speaker_relevance(text, speakers)
        
        # Combine scores - if both topics and speakers are specified,
        # we want segments that match both, so use a weighted average
        if topics and speakers:
            return 0.6 * topic_score + 0.4 * speaker_score
        elif topics:
            return topic_score
        elif speakers:
            return speaker_score
        else:
            return 0.5  # Default score if no preferences
    
    def _calculate_topic_relevance(self, text, topics):
        """Calculate topic relevance score
        
        Args:
            text (str): Text to analyze
            topics (list): List of topics
            
        Returns:
            float: Topic relevance score between 0 and 1
        """
        # Simple keyword matching
        text_lower = text.lower()
        
        # Count occurrences of each topic
        topic_counts = {}
        for topic in topics:
            topic_lower = topic.lower()
            count = text_lower.count(topic_lower)
            
            # Check for related terms if spaCy is available
            if self.nlp:
                doc = self.nlp(text)
                for token in doc:
                    if token.lemma_.lower() == topic_lower:
                        count += 1
            
            topic_counts[topic] = count
        
        # Calculate score based on frequency and distribution
        if not topic_counts:
            return 0
        
        # Normalize by text length
        text_length = len(text.split())
        normalized_counts = {t: min(1.0, c / max(1, text_length / 20)) for t, c in topic_counts.items()}
        
        # Average score across all topics
        avg_score = sum(normalized_counts.values()) / len(normalized_counts)
        
        # Boost score if multiple topics are mentioned
        topics_mentioned = sum(1 for c in topic_counts.values() if c > 0)
        diversity_boost = min(1.0, topics_mentioned / len(topics))
        
        return min(1.0, avg_score * 0.7 + diversity_boost * 0.3)
    
    def _calculate_speaker_relevance(self, text, speakers):
        """Calculate speaker relevance score
        
        Args:
            text (str): Text to analyze
            speakers (list): List of speakers
            
        Returns:
            float: Speaker relevance score between 0 and 1
        """
        # Simple speaker name matching
        text_lower = text.lower()
        
        # Count occurrences of each speaker
        speaker_counts = {}
        for speaker in speakers:
            speaker_lower = speaker.lower()
            count = text_lower.count(speaker_lower)
            speaker_counts[speaker] = count
        
        # Calculate score based on frequency
        if not speaker_counts:
            return 0
        
        # If any speaker is mentioned, consider it relevant
        speakers_mentioned = sum(1 for c in speaker_counts.values() if c > 0)
        if speakers_mentioned > 0:
            return min(1.0, speakers_mentioned / len(speakers))
        
        return 0
    
    def _generate_summary(self, text, max_length=100):
        """Generate a summary for a text segment
        
        Args:
            text (str): Text to summarize
            max_length (int): Maximum summary length
            
        Returns:
            str: Summary text
        """
        # Use extractive summarization with NLTK
        sentences = nltk.sent_tokenize(text)
        
        if len(sentences) <= 2:
            return text[:max_length] + ('...' if len(text) > max_length else '')
        
        # Calculate sentence scores using TF-IDF
        vectorizer = TfidfVectorizer(stop_words='english')
        try:
            tfidf_matrix = vectorizer.fit_transform(sentences)
            sentence_scores = np.array([tfidf_matrix[i].sum() for i in range(len(sentences))])
        except:
            # Fallback if TF-IDF fails
            return sentences[0]
        
        # Get top sentences
        top_indices = sentence_scores.argsort()[-2:][::-1]
        top_indices.sort()  # Sort by position in text
        
        # Combine top sentences
        summary = ' '.join([sentences[i] for i in top_indices])
        
        # Truncate if too long
        if len(summary) > max_length:
            summary = summary[:max_length] + '...'
        
        return summary
    
    def _save_segments(self, path, segments):
        """Save segments to file
        
        Args:
            path (Path): Path to save segments
            segments (list): List of segment dictionaries
        """
        with open(path, 'w') as f:
            json.dump(segments, f, indent=2)
    
    def _load_segments(self, path):
        """Load segments from file
        
        Args:
            path (Path): Path to segments file
            
        Returns:
            list: List of segment dictionaries
        """
        with open(path, 'r') as f:
            return json.load(f)
