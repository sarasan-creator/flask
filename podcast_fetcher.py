"""
Podcast Fetcher Module - Handles fetching podcast episodes from various sources
"""
import os
import json
import requests
import feedparser
from pathlib import Path
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import re

class PodcastFetcher:
    """Handles fetching and caching podcast episodes"""
    
    def __init__(self, cache_dir='data/podcasts'):
        """Initialize podcast fetcher
        
        Args:
            cache_dir (str): Directory to cache podcast data
        """
        self.cache_dir = Path(cache_dir)
        self.cache_file = self.cache_dir / 'podcast_cache.json'
        self.api_key = os.getenv('PODCAST_API_KEY', '')
        
        # Create cache directory if it doesn't exist
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Initialize cache if it doesn't exist
        if not self.cache_file.exists():
            self._save_cache({
                'podcasts': {},
                'last_updated': datetime.now().isoformat()
            })
    
    def search_podcasts(self, query):
        """Search for podcasts by query
        
        Args:
            query (str): Search query
            
        Returns:
            list: List of podcast dictionaries
        """
        # Check if we have a Listen Notes API key
        if self.api_key:
            return self._search_listen_notes(query)
        else:
            # Fallback to iTunes API which doesn't require authentication
            return self._search_itunes(query)
    
    def _search_listen_notes(self, query):
        """Search podcasts using Listen Notes API
        
        Args:
            query (str): Search query
            
        Returns:
            list: List of podcast dictionaries
        """
        url = "https://listen-api.listennotes.com/api/v2/search"
        headers = {
            'X-ListenAPI-Key': self.api_key,
        }
        params = {
            'q': query,
            'type': 'podcast',
            'sort_by_date': 0,
            'language': 'English'
        }
        
        try:
            response = requests.get(url, headers=headers, params=params)
            data = response.json()
            
            podcasts = []
            for result in data.get('results', []):
                podcasts.append({
                    'id': result.get('id'),
                    'title': result.get('title_original'),
                    'publisher': result.get('publisher_original'),
                    'image': result.get('image'),
                    'feed_url': result.get('rss')
                })
            
            return podcasts
        except Exception as e:
            print(f"Error searching Listen Notes: {e}")
            return []
    
    def _search_itunes(self, query):
        """Search podcasts using iTunes API
        
        Args:
            query (str): Search query
            
        Returns:
            list: List of podcast dictionaries
        """
        url = "https://itunes.apple.com/search"
        params = {
            'term': query,
            'entity': 'podcast',
            'limit': 20
        }
        
        try:
            response = requests.get(url, params=params)
            data = response.json()
            
            podcasts = []
            for result in data.get('results', []):
                podcasts.append({
                    'id': str(result.get('collectionId')),
                    'title': result.get('collectionName'),
                    'publisher': result.get('artistName'),
                    'image': result.get('artworkUrl600'),
                    'feed_url': result.get('feedUrl')
                })
            
            return podcasts
        except Exception as e:
            print(f"Error searching iTunes: {e}")
            return []
    
    def get_speakers(self, podcast_id):
        """Get speakers from a podcast
        
        Args:
            podcast_id (str): Podcast ID
            
        Returns:
            list: List of speaker names
        """
        # This would typically require more sophisticated analysis
        # For now, we'll return a placeholder implementation
        cache = self._load_cache()
        
        if podcast_id in cache['podcasts']:
            # Extract unique speakers from cached episodes
            speakers = set()
            for episode in cache['podcasts'][podcast_id].get('episodes', []):
                if 'speakers' in episode:
                    speakers.update(episode['speakers'])
            
            return list(speakers)
        
        return []
    
    def recommend_podcasts_by_topic(self, topic, limit=5):
        """Recommend podcasts based on a topic
        
        Args:
            topic (str): Topic to find podcasts for
            limit (int): Maximum number of podcasts to return
            
        Returns:
            list: List of podcast dictionaries with reliability score
        """
        # Search for podcasts related to the topic
        podcasts = self.search_podcasts(topic)
        
        if not podcasts:
            # Define some reliable podcasts for common topics if API returns nothing
            topic_lower = topic.lower()
            default_podcasts = []
            
            if any(t in topic_lower for t in ['tech', 'technology', 'programming', 'software', 'computer']):
                default_podcasts = [
                    {
                        'id': 'tech-1',
                        'title': 'TechCrunch: Startup Stories',
                        'publisher': 'TechCrunch',
                        'image': 'https://via.placeholder.com/300?text=TechCrunch',
                        'reliability': 'High - 4.8/5 rating',
                        'feed_url': 'https://example.com/techcrunch'
                    },
                    {
                        'id': 'tech-2',
                        'title': 'CodeNewbie',
                        'publisher': 'Developer Media',
                        'image': 'https://via.placeholder.com/300?text=CodeNewbie',
                        'reliability': 'High - 4.7/5 rating',
                        'feed_url': 'https://example.com/codenewbie'
                    },
                    {
                        'id': 'tech-3',
                        'title': 'The Changelog',
                        'publisher': 'Changelog Media',
                        'image': 'https://via.placeholder.com/300?text=Changelog',
                        'reliability': 'High - 4.9/5 rating',
                        'feed_url': 'https://example.com/changelog'
                    }
                ]
            elif any(t in topic_lower for t in ['science', 'research', 'discovery', 'nature']):
                default_podcasts = [
                    {
                        'id': 'sci-1',
                        'title': 'Science Friday',
                        'publisher': 'NPR',
                        'image': 'https://via.placeholder.com/300?text=ScienceFriday',
                        'reliability': 'High - 4.9/5 rating',
                        'feed_url': 'https://example.com/sciencefriday'
                    },
                    {
                        'id': 'sci-2',
                        'title': 'StarTalk Radio',
                        'publisher': 'Neil deGrasse Tyson',
                        'image': 'https://via.placeholder.com/300?text=StarTalk',
                        'reliability': 'High - 4.8/5 rating',
                        'feed_url': 'https://example.com/startalk'
                    }
                ]
            elif any(t in topic_lower for t in ['health', 'wellness', 'medicine', 'fitness', 'nutrition']):
                default_podcasts = [
                    {
                        'id': 'health-1',
                        'title': "The Doctor's Farmacy",
                        'publisher': 'Dr. Mark Hyman',
                        'image': 'https://via.placeholder.com/300?text=DrFarmacy',
                        'reliability': 'High - 4.7/5 rating',
                        'feed_url': 'https://example.com/doctorsfarmacy'
                    },
                    {
                        'id': 'health-2',
                        'title': 'The Peter Attia Drive',
                        'publisher': 'Peter Attia, MD',
                        'image': 'https://via.placeholder.com/300?text=PeterAttia',
                        'reliability': 'High - 4.9/5 rating',
                        'feed_url': 'https://example.com/peterattia'
                    }
                ]
            elif any(t in topic_lower for t in ['business', 'entrepreneur', 'startup', 'finance', 'economics']):
                default_podcasts = [
                    {
                        'id': 'biz-1',
                        'title': 'How I Built This',
                        'publisher': 'NPR',
                        'image': 'https://via.placeholder.com/300?text=HowIBuiltThis',
                        'reliability': 'High - 4.9/5 rating',
                        'feed_url': 'https://example.com/howibuiltthis'
                    },
                    {
                        'id': 'biz-2',
                        'title': 'The Tim Ferriss Show',
                        'publisher': 'Tim Ferriss',
                        'image': 'https://via.placeholder.com/300?text=TimFerriss',
                        'reliability': 'High - 4.8/5 rating',
                        'feed_url': 'https://example.com/timferriss'
                    }
                ]
                
            if default_podcasts:
                return default_podcasts[:limit]
        
        # Add reliability info to podcast results
        enhanced_podcasts = []
        for podcast in podcasts[:limit]:
            # Add reliability metrics (in a real app, this would come from actual data)
            podcast['reliability'] = 'Medium - Based on listener reviews'
            
            # Check if title contains topic for better relevance
            title_lower = podcast.get('title', '').lower()
            if topic.lower() in title_lower:
                podcast['reliability'] = 'High - Directly matches your topic'
                
            enhanced_podcasts.append(podcast)
            
        return enhanced_podcasts
    
    def recommend_speakers_by_topic(self, topic, limit=10):
        """Recommend speakers based on a topic
        
        Args:
            topic (str): Topic to find speakers for
            limit (int): Maximum number of speakers to return
            
        Returns:
            list: List of speaker dictionaries with podcast info and reliability metrics
        """
        # First get podcasts related to the topic
        podcasts = self.recommend_podcasts_by_topic(topic, limit=3)
        
        speakers = []
        cache = self._load_cache()
        topic_lower = topic.lower()
        
        # Define reliable speakers for common topics
        reliable_speakers = {}
        
        if any(t in topic_lower for t in ['tech', 'technology', 'programming', 'software', 'computer']):
            reliable_speakers = {
                'Lex Fridman': {
                    'expertise': 'AI, Machine Learning, Technology',
                    'reliability': 'High - Academic and industry expert',
                    'podcast_title': 'Lex Fridman Podcast'
                },
                'Kevin Rose': {
                    'expertise': 'Tech Entrepreneurship, Startups',
                    'reliability': 'High - Founded multiple tech companies',
                    'podcast_title': 'Modern Finance'
                },
                'Kara Swisher': {
                    'expertise': 'Tech Journalism, Silicon Valley',
                    'reliability': 'High - Veteran tech journalist',
                    'podcast_title': 'Decoder'
                }
            }
        elif any(t in topic_lower for t in ['science', 'research', 'discovery', 'nature']):
            reliable_speakers = {
                'Neil deGrasse Tyson': {
                    'expertise': 'Astrophysics, Science Communication',
                    'reliability': 'High - Renowned astrophysicist',
                    'podcast_title': 'StarTalk Radio'
                },
                'Jane Goodall': {
                    'expertise': 'Primatology, Conservation',
                    'reliability': 'High - World-leading expert',
                    'podcast_title': 'The Jane Goodall Hopecast'
                }
            }
        elif any(t in topic_lower for t in ['health', 'wellness', 'medicine', 'fitness', 'nutrition']):
            reliable_speakers = {
                'Dr. Peter Attia': {
                    'expertise': 'Longevity Medicine, Performance',
                    'reliability': 'High - MD specializing in longevity',
                    'podcast_title': 'The Peter Attia Drive'
                },
                'Dr. Andrew Huberman': {
                    'expertise': 'Neuroscience, Health Optimization',
                    'reliability': 'High - Stanford neuroscience professor',
                    'podcast_title': 'Huberman Lab'
                }
            }
        elif any(t in topic_lower for t in ['business', 'entrepreneur', 'startup', 'finance', 'economics']):
            reliable_speakers = {
                'Tim Ferriss': {
                    'expertise': 'Entrepreneurship, Investing, Optimization',
                    'reliability': 'High - Bestselling author and investor',
                    'podcast_title': 'The Tim Ferriss Show'
                },
                'Guy Raz': {
                    'expertise': 'Business Stories, Entrepreneurship',
                    'reliability': 'High - NPR host and journalist',
                    'podcast_title': 'How I Built This'
                }
            }
            
        # Start with reliable speakers for this topic
        reliable_speaker_list = []
        for name, info in reliable_speakers.items():
            reliable_speaker_list.append({
                'name': name,
                'podcast_title': info['podcast_title'],
                'expertise': info['expertise'],
                'reliability': info['reliability'],
                'podcast_image': f'https://via.placeholder.com/100?text={name.replace(" ", "+")}'
            })
            
        # If we have enough reliable speakers, return them
        if len(reliable_speaker_list) >= limit:
            return reliable_speaker_list[:limit]
        
        # For each podcast, get speakers
        for podcast in podcasts:
            podcast_id = podcast['id']
            podcast_speakers = self.get_speakers(podcast_id)
            podcast_reliability = podcast.get('reliability', 'Medium')
            
            # If no speakers found in cache, generate some based on the podcast name
            if not podcast_speakers and 'title' in podcast:
                # Create some synthetic speakers based on podcast title and topic
                podcast_speakers = []
                
                # More specific speakers based on the topic
                if any(t in topic_lower for t in ['tech', 'technology', 'programming', 'software']):
                    if 'data' in podcast['title'].lower() or 'ai' in podcast['title'].lower():
                        podcast_speakers.extend(["Data Scientist", "AI Researcher"])
                    elif 'web' in podcast['title'].lower():
                        podcast_speakers.extend(["Web Developer", "UX Designer"])
                    elif 'mobile' in podcast['title'].lower():
                        podcast_speakers.extend(["Mobile App Developer", "iOS Engineer"])
                    else:
                        podcast_speakers.extend(["Software Engineer", "Technology Analyst"])
                elif any(t in topic_lower for t in ['science', 'research']):
                    if 'physics' in podcast['title'].lower():
                        podcast_speakers.extend(["Physicist", "Quantum Researcher"])
                    elif 'biology' in podcast['title'].lower():
                        podcast_speakers.extend(["Biologist", "Genetics Researcher"])
                    else:
                        podcast_speakers.extend(["Scientist", "Research Professor"])
                elif any(t in topic_lower for t in ['business', 'entrepreneurship']):
                    if 'startup' in podcast['title'].lower():
                        podcast_speakers.extend(["Startup Founder", "Venture Capitalist"])
                    elif 'finance' in podcast['title'].lower():
                        podcast_speakers.extend(["Financial Analyst", "Investment Advisor"])
                    else:
                        podcast_speakers.extend(["Business Strategist", "Industry Executive"])
                elif any(t in topic_lower for t in ['health', 'wellness', 'fitness']):
                    if 'nutrition' in podcast['title'].lower():
                        podcast_speakers.extend(["Registered Dietitian", "Nutrition Researcher"])
                    elif 'mental' in podcast['title'].lower():
                        podcast_speakers.extend(["Psychologist", "Mental Health Expert"])
                    else:
                        podcast_speakers.extend(["Health Expert", "Medical Professional"])
                else:
                    podcast_speakers.extend(["Subject Matter Expert", "Podcast Host"])
            
            # Add speakers with podcast info and reliability metrics
            for speaker in podcast_speakers[:limit // len(podcasts) + 1]:
                expertise = ''
                reliability = 'Medium - Based on podcast relevance'
                
                # Generate specific expertise based on speaker name and topic
                if 'scientist' in speaker.lower() or 'researcher' in speaker.lower():
                    expertise = f"{topic} Research and Analysis"
                elif 'engineer' in speaker.lower() or 'developer' in speaker.lower():
                    expertise = f"{topic} Development and Engineering"
                elif 'expert' in speaker.lower() or 'professional' in speaker.lower():
                    expertise = f"{topic} Professional Practice"
                elif 'host' in speaker.lower():
                    expertise = f"{topic} Communication and Interviews"
                else:
                    expertise = f"{topic} Specialist"
                
                # Higher reliability for speakers from high-reliability podcasts
                if 'High' in podcast_reliability:
                    reliability = 'High - Featured on top-rated podcast'
                
                speakers.append({
                    'name': speaker,
                    'podcast_id': podcast_id,
                    'podcast_title': podcast.get('title', ''),
                    'podcast_image': podcast.get('image', ''),
                    'expertise': expertise,
                    'reliability': reliability
                })
        
        # Combine reliable speakers with discovered ones
        all_speakers = reliable_speaker_list + speakers
        
        # Return unique speakers up to the limit
        unique_speakers = {}
        for speaker in all_speakers:
            if speaker['name'] not in unique_speakers:
                unique_speakers[speaker['name']] = speaker
                
        return list(unique_speakers.values())[:limit]
    
    def fetch_episodes(self, topics, limit=10):
        """Fetch podcast episodes based on topics
        
        Args:
            topics (list): List of topics to filter by
            limit (int): Maximum number of episodes to return
            
        Returns:
            list: List of episode dictionaries
        """
        # First, search for podcasts related to the topics
        all_podcasts = []
        for topic in topics:
            podcasts = self.search_podcasts(topic)
            all_podcasts.extend(podcasts)
        
        # Remove duplicates
        unique_podcasts = {p['id']: p for p in all_podcasts}.values()
        
        # Fetch episodes for each podcast
        all_episodes = []
        for podcast in unique_podcasts:
            episodes = self._fetch_podcast_episodes(podcast)
            all_episodes.extend(episodes)
        
        # Sort by publication date (newest first)
        all_episodes.sort(key=lambda x: x.get('published_date', ''), reverse=True)
        
        # Return limited number of episodes
        return all_episodes[:limit]
    
    def _fetch_podcast_episodes(self, podcast):
        """Fetch episodes for a specific podcast
        
        Args:
            podcast (dict): Podcast information
            
        Returns:
            list: List of episode dictionaries
        """
        cache = self._load_cache()
        podcast_id = podcast['id']
        feed_url = podcast['feed_url']
        
        # Check if we have cached data that's less than a day old
        if podcast_id in cache['podcasts']:
            cached_podcast = cache['podcasts'][podcast_id]
            last_updated = datetime.fromisoformat(cached_podcast.get('last_updated'))
            
            if datetime.now() - last_updated < timedelta(days=1):
                return cached_podcast.get('episodes', [])
        
        # If not in cache or cache is old, fetch from feed
        try:
            feed = feedparser.parse(feed_url)
            
            episodes = []
            for entry in feed.entries[:20]:  # Limit to 20 most recent episodes
                # Extract audio URL
                audio_url = None
                for link in entry.get('links', []):
                    if link.get('type', '').startswith('audio/'):
                        audio_url = link.get('href')
                        break
                
                if not audio_url and 'enclosures' in entry:
                    for enclosure in entry.enclosures:
                        if enclosure.get('type', '').startswith('audio/'):
                            audio_url = enclosure.get('href')
                            break
                
                if audio_url:
                    # Parse publication date
                    published_date = entry.get('published', '')
                    
                    # Create episode dictionary
                    episode = {
                        'id': entry.get('id', ''),
                        'title': entry.get('title', ''),
                        'description': self._clean_html(entry.get('summary', '')),
                        'audio_url': audio_url,
                        'published_date': published_date,
                        'podcast': podcast['title'],
                        'podcast_id': podcast_id,
                        'image': podcast.get('image', '')
                    }
                    
                    # Try to enhance the artwork
                    enhanced_image = self._get_itunes_artwork(podcast['title'])
                    if enhanced_image:
                        episode['image'] = enhanced_image
                    
                    episodes.append(episode)
            
            # Update cache
            if podcast_id not in cache['podcasts']:
                cache['podcasts'][podcast_id] = {}
            
            cache['podcasts'][podcast_id] = {
                'title': podcast['title'],
                'publisher': podcast.get('publisher', ''),
                'feed_url': feed_url,
                'last_updated': datetime.now().isoformat(),
                'episodes': episodes
            }
            
            self._save_cache(cache)
            
            return episodes
        
        except Exception as e:
            print(f"Error fetching podcast episodes: {e}")
            
            # Return cached episodes if available
            if podcast_id in cache['podcasts']:
                return cache['podcasts'][podcast_id].get('episodes', [])
            
            return []
    
    def _clean_html(self, html_text):
        """Clean HTML from text
        
        Args:
            html_text (str): HTML text
            
        Returns:
            str: Clean text
        """
        if not html_text:
            return ""
        
        soup = BeautifulSoup(html_text, 'html.parser')
        return soup.get_text(separator=' ', strip=True)
    
    def _load_cache(self):
        """Load podcast cache from file
        
        Returns:
            dict: Cache dictionary
        """
        if not self.cache_file.exists():
            return {
                'podcasts': {},
                'last_updated': datetime.now().isoformat()
            }
        
        with open(self.cache_file, 'r') as f:
            return json.load(f)
    
    def _save_cache(self, cache):
        """Save podcast cache to file
        
        Args:
            cache (dict): Cache dictionary
        """
        with open(self.cache_file, 'w') as f:
            json.dump(cache, f, indent=2)
            
    def get_enhanced_artwork(self, podcast_id=None, podcast_title=None):
        """Get higher quality podcast artwork using iTunes API with improved error handling
        
        Args:
            podcast_id (str, optional): Podcast ID
            podcast_title (str, optional): Podcast title as fallback
            
        Returns:
            str: URL to artwork or fallback image
        """
        # Default artwork if all else fails
        default_artwork = 'https://podcastindex.org/images/no-podcast-image.png'
        
        # Try to use the podcast title if provided
        search_term = podcast_title
        
        # If no title but we have an ID, try to get it from cache
        if not search_term and podcast_id:
            cache = self._load_cache()
            if podcast_id in cache['podcasts']:
                search_term = cache['podcasts'][podcast_id].get('title')
                
        if not search_term:
            # No search term available
            return default_artwork
            
        try:
            # Prepare the search term for URL - be more specific with "podcast" in search
            encoded_term = quote(f"{search_term} podcast")
            
            # Use iTunes API to search for the podcast with timeout
            url = f"https://itunes.apple.com/search?term={encoded_term}&media=podcast&entity=podcast&limit=3"
            response = requests.get(url, timeout=5)
            response.raise_for_status()  # Raise exception for 4XX/5XX responses
            
            data = response.json()
            
            # Check if we got any results
            if data.get('resultCount', 0) > 0:
                # Try to find an exact match first
                best_match = None
                for result in data['results']:
                    if result.get('collectionName', '').lower() == search_term.lower():
                        best_match = result
                        break
                
                # If no exact match, use the first result
                if not best_match and len(data['results']) > 0:
                    best_match = data['results'][0]
                
                if best_match:
                    # Get the highest resolution artwork available
                    artwork_url = best_match.get('artworkUrl600') or \
                                 best_match.get('artworkUrl100') or \
                                 best_match.get('artworkUrl60')
                    
                    if artwork_url:
                        # Replace small image with the largest available
                        artwork_url = artwork_url.replace('60x60', '600x600')
                        artwork_url = artwork_url.replace('100x100', '600x600')
                        print(f"Found high-quality artwork for: {search_term}")
                        return artwork_url
        
        except requests.exceptions.RequestException as e:
            print(f"API request failed while fetching artwork: {e}")
        except ValueError as e:  # JSON parsing error
            print(f"Failed to parse API response for artwork: {e}")
        except Exception as e:
            print(f"Error fetching artwork for {search_term}: {e}")
        
        print(f"Using default artwork for: {search_term}")
        return default_artwork

    def fetch_podcast_episodes(self, podcast_id):
        """Fetch episodes for a specific podcast
        
        Args:
            podcast_id (str): ID of the podcast
            
        Returns:
            list: List of episode dictionaries
        """
        try:
            # Use the podcast cache if available
            cache = self._load_cache()
            if podcast_id in cache['podcasts']:
                podcast_data = cache['podcasts'][podcast_id]
                if 'episodes' in podcast_data and len(podcast_data['episodes']) > 0:
                    print(f"Retrieved {len(podcast_data['episodes'])} episodes from cache for podcast {podcast_id}")
                    return podcast_data['episodes']
            
            # If not in cache or no episodes, fetch directly from API
            if not self.api_key:
                print("No API key available for podcast fetching")
                return []
                
            headers = {'X-ListenAPI-Key': self.api_key}
            podcast_url = f"https://listen-api.listennotes.com/api/v2/podcasts/{podcast_id}?sort=recent_first"
            
            print(f"Fetching podcast data from Listen Notes API: {podcast_url}")
            try:
                response = requests.get(podcast_url, headers=headers, timeout=10)
                response.raise_for_status()  # Raise exception for 4XX/5XX responses
                data = response.json()
            except requests.exceptions.RequestException as e:
                print(f"API request failed: {e}")
                # Return empty list for API failures
                return []
            except ValueError as e:  # JSON parsing error
                print(f"Failed to parse API response: {e}")
                return []
            
            if 'episodes' in data:
                episodes = []
                for episode in data.get('episodes', []):
                    # Format to match our standard episode structure
                    episode_dict = {
                        'id': episode.get('id'),
                        'title': episode.get('title'),
                        'podcast': data.get('title'),
                        'podcast_id': podcast_id,
                        'audio_url': episode.get('audio'),
                        'image': episode.get('image', data.get('image', ''))
                    }
                    episodes.append(episode_dict)
                    
                # Update cache with these episodes
                if podcast_id not in cache['podcasts']:
                    cache['podcasts'][podcast_id] = {}
                
                cache['podcasts'][podcast_id]['episodes'] = episodes
                cache['podcasts'][podcast_id]['title'] = data.get('title', '')
                cache['podcasts'][podcast_id]['last_updated'] = datetime.now().isoformat()
                
                self._save_cache(cache)
                print(f"Saved {len(episodes)} episodes to cache for podcast {podcast_id}")
                return episodes
                
        except Exception as e:
            print(f"Error fetching episodes for podcast {podcast_id}: {e}")
            
        # Return empty list if nothing found or error occurred
        return []
    
    def _get_itunes_artwork(self, podcast_title):
        """Get high-quality podcast artwork from iTunes API
        
        Args:
            podcast_title (str): Title of the podcast
            
        Returns:
            str: URL to high-quality artwork image
        """
        try:
            # Clean the title for search
            clean_title = re.sub(r'[^\w\s]', '', podcast_title)
            url = "https://itunes.apple.com/search"
            params = {
                'term': clean_title,
                'entity': 'podcast',
                'limit': 10,  # Increase limit to find better matches
                'media': 'podcast',
                'attribute': 'titleTerm'
            }
            
            response = requests.get(url, params=params, timeout=10)  # Add timeout
            data = response.json()
            
            if data.get('resultCount', 0) > 0:
                # Get the best matching result
                best_match = None
                highest_score = 0
                
                for result in data.get('results', []):
                    collection_name = result.get('collectionName', '')
                    # Simple similarity score based on common words
                    score = self._similarity_score(clean_title, collection_name)
                    
                    if score > highest_score:
                        highest_score = score
                        best_match = result
                
                if best_match:
                    # Get highest quality artwork available - try different sizes
                    artwork_url = best_match.get('artworkUrl600')
                    if not artwork_url:
                        artwork_url = best_match.get('artworkUrl300', '')
                    if not artwork_url:
                        artwork_url = best_match.get('artworkUrl100', '')
                        # Convert to larger size if possible
                        artwork_url = artwork_url.replace('100x100', '600x600')
                    
                    # Make sure the URL is valid
                    if artwork_url and artwork_url.startswith(('http://', 'https://')):
                        print(f"Successfully retrieved artwork for {podcast_title}")
                        return artwork_url
            
            # Try alternate search if first search fails
            if not best_match:
                params = {
                    'term': clean_title,
                    'entity': 'podcast',
                    'limit': 5
                }
                response = requests.get(url, params=params, timeout=10)
                data = response.json()
                
                if data.get('resultCount', 0) > 0:
                    # Just get the first result for simplicity in fallback
                    result = data.get('results', [])[0]
                    artwork_url = result.get('artworkUrl600') or result.get('artworkUrl100', '')
                    if artwork_url and artwork_url.startswith(('http://', 'https://')):
                        return artwork_url
        
        except Exception as e:
            print(f"Error fetching podcast artwork from iTunes: {e}")
        
        # Use a better default placeholder with podcast title
        default_url = f'https://via.placeholder.com/600/6a0dad/ffffff?text={podcast_title.replace(" ", "+").replace("&", "and")}'
        return default_url
    
    def _similarity_score(self, str1, str2):
        """Calculate simple similarity score between two strings
        
        Args:
            str1 (str): First string
            str2 (str): Second string
            
        Returns:
            float: Similarity score between 0 and 1
        """
        # Convert to lowercase and split into words
        words1 = set(str1.lower().split())
        words2 = set(str2.lower().split())
        
        # Count common words
        common_words = words1.intersection(words2)
        
        # Calculate Jaccard similarity
        if len(words1) == 0 or len(words2) == 0:
            return 0
            
        return len(common_words) / len(words1.union(words2))
