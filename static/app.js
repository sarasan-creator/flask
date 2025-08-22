/**
 * Personalized Podcast Digest - Main JavaScript
 */

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeTooltips();
    initializeAudioPlayer();
    initializePreferencesPage();
});

/**
 * Initialize Bootstrap tooltips
 */
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

/**
 * Initialize audio player functionality
 */
function initializeAudioPlayer() {
    // Check if we're on the playlist page
    const audioPlayer = document.getElementById('audioPlayer');
    if (!audioPlayer) return;

    // Player elements
    const playBtn = document.getElementById('playBtn');
    const prevBtn = document.getElementById('prevBtn');
    const nextBtn = document.getElementById('nextBtn');
    const rewindBtn = document.getElementById('rewindBtn');
    const forwardBtn = document.getElementById('forwardBtn');
    const progressBar = document.getElementById('progressBar');
    const progressFill = document.getElementById('progressFill');
    const currentTime = document.getElementById('currentTime');
    const totalTime = document.getElementById('totalTime');
    const volumeControl = document.getElementById('volumeControl');
    const muteBtn = document.getElementById('muteBtn');
    
    // Audio state
    let isPlaying = false;
    let isMuted = false;
    let currentSegmentIndex = -1;
    let segments = [];
    
    // Try to get segments data from the page
    try {
        segments = JSON.parse(document.getElementById('playlistData').textContent);
    } catch (e) {
        console.error('Error loading playlist data:', e);
    }
    
    // Format time function (converts seconds to MM:SS format)
    function formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        return `${mins}:${secs < 10 ? '0' : ''}${secs}`;
    }
    
    // Update player display
    function updatePlayerDisplay() {
        if (currentSegmentIndex >= 0 && currentSegmentIndex < segments.length) {
            const segment = segments[currentSegmentIndex];
            
            // Update title and podcast info
            document.getElementById('currentTitle').textContent = segment.episode_title;
            document.getElementById('currentPodcast').textContent = segment.podcast_title;
            
            // Update play button icon
            playBtn.innerHTML = isPlaying ? 
                '<i class="bi bi-pause-fill"></i>' : 
                '<i class="bi bi-play-fill"></i>';
            
            // Update mute button icon
            muteBtn.innerHTML = isMuted ?
                '<i class="bi bi-volume-mute-fill"></i>' :
                '<i class="bi bi-volume-up-fill"></i>';
            
            // Highlight active segment in list
            document.querySelectorAll('.segment-item').forEach(item => {
                item.classList.remove('active');
            });
            
            const activeSegment = document.querySelector(`.segment-item[data-segment-index="${currentSegmentIndex}"]`);
            if (activeSegment) {
                activeSegment.classList.add('active');
                // Scroll into view if not visible
                activeSegment.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            }
        }
    }
    
    // Play a specific segment
    function playSegment(index) {
        if (index >= 0 && index < segments.length) {
            currentSegmentIndex = index;
            const segment = segments[index];
            
            // In a real implementation, we would:
            // 1. Load the audio file
            // 2. Seek to the start time (segment.start)
            // 3. Set up an event to stop or move to next segment at end time (segment.end)
            
            // For this demo, we'll simulate with the audio element
            audioPlayer.src = segment.audio_url || '#'; // Use placeholder if no real URL
            audioPlayer.currentTime = 0;
            
            // Update display before playing
            updatePlayerDisplay();
            
            // Start playing
            const playPromise = audioPlayer.play();
            
            if (playPromise !== undefined) {
                playPromise.then(() => {
                    isPlaying = true;
                    updatePlayerDisplay();
                }).catch(error => {
                    console.error('Error playing audio:', error);
                    // Show error message to user
                    showNotification('Error playing audio. Please try again.', 'error');
                });
            }
        }
    }
    
    // Toggle play/pause
    function togglePlay() {
        if (currentSegmentIndex === -1 && segments.length > 0) {
            // If no segment is selected, play the first one
            playSegment(0);
            return;
        }
        
        if (isPlaying) {
            audioPlayer.pause();
            isPlaying = false;
        } else {
            const playPromise = audioPlayer.play();
            
            if (playPromise !== undefined) {
                playPromise.then(() => {
                    isPlaying = true;
                }).catch(error => {
                    console.error('Error playing audio:', error);
                });
            }
        }
        
        updatePlayerDisplay();
    }
    
    // Play next segment
    function playNext() {
        if (currentSegmentIndex < segments.length - 1) {
            playSegment(currentSegmentIndex + 1);
        }
    }
    
    // Play previous segment
    function playPrevious() {
        if (currentSegmentIndex > 0) {
            playSegment(currentSegmentIndex - 1);
        }
    }
    
    // Seek forward 10 seconds
    function seekForward() {
        audioPlayer.currentTime = Math.min(audioPlayer.currentTime + 10, audioPlayer.duration);
    }
    
    // Seek backward 10 seconds
    function seekBackward() {
        audioPlayer.currentTime = Math.max(audioPlayer.currentTime - 10, 0);
    }
    
    // Toggle mute
    function toggleMute() {
        audioPlayer.muted = !audioPlayer.muted;
        isMuted = audioPlayer.muted;
        updatePlayerDisplay();
    }
    
    // Update progress bar
    function updateProgress() {
        if (audioPlayer.duration) {
            const progress = (audioPlayer.currentTime / audioPlayer.duration) * 100;
            progressFill.style.width = `${progress}%`;
            currentTime.textContent = formatTime(audioPlayer.currentTime);
            totalTime.textContent = formatTime(audioPlayer.duration);
        }
    }
    
    // Seek to position in progress bar
    function seekToPosition(e) {
        const rect = progressBar.getBoundingClientRect();
        const pos = (e.clientX - rect.left) / rect.width;
        audioPlayer.currentTime = pos * audioPlayer.duration;
    }
    
    // Set volume
    function setVolume() {
        audioPlayer.volume = volumeControl.value;
        
        // Update mute state based on volume
        if (parseFloat(volumeControl.value) === 0) {
            audioPlayer.muted = true;
            isMuted = true;
        } else if (isMuted) {
            audioPlayer.muted = false;
            isMuted = false;
        }
        
        updatePlayerDisplay();
    }
    
    // Show notification
    function showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show`;
        notification.setAttribute('role', 'alert');
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
        `;
        
        // Add to notification container
        const container = document.getElementById('notificationContainer') || document.body;
        container.appendChild(notification);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            notification.classList.remove('show');
            setTimeout(() => {
                notification.remove();
            }, 300);
        }, 5000);
    }
    
    // Add event listeners if elements exist
    if (playBtn) playBtn.addEventListener('click', togglePlay);
    if (prevBtn) prevBtn.addEventListener('click', playPrevious);
    if (nextBtn) nextBtn.addEventListener('click', playNext);
    if (rewindBtn) rewindBtn.addEventListener('click', seekBackward);
    if (forwardBtn) forwardBtn.addEventListener('click', seekForward);
    if (muteBtn) muteBtn.addEventListener('click', toggleMute);
    if (progressBar) progressBar.addEventListener('click', seekToPosition);
    if (volumeControl) volumeControl.addEventListener('input', setVolume);
    
    // Audio element event listeners
    if (audioPlayer) {
        audioPlayer.addEventListener('timeupdate', updateProgress);
        audioPlayer.addEventListener('ended', playNext);
        audioPlayer.addEventListener('play', () => {
            isPlaying = true;
            updatePlayerDisplay();
        });
        audioPlayer.addEventListener('pause', () => {
            isPlaying = false;
            updatePlayerDisplay();
        });
    }
    
    // Segment item click events
    document.querySelectorAll('.segment-item').forEach(item => {
        item.addEventListener('click', function() {
            const index = parseInt(this.dataset.segmentIndex);
            playSegment(index);
        });
    });
    
    // Initialize with first segment selected but not playing
    if (segments.length > 0) {
        currentSegmentIndex = 0;
        updatePlayerDisplay();
        
        // Set initial times
        const segment = segments[0];
        const duration = segment.end - segment.start;
        totalTime.textContent = formatTime(duration);
    }
}

/**
 * Initialize preferences page functionality
 */
function initializePreferencesPage() {
    // Check if we're on the preferences page
    const preferencesForm = document.getElementById('preferencesForm');
    if (!preferencesForm) return;
    
    // Elements
    const topicInput = document.getElementById('topicInput');
    const addTopicBtn = document.getElementById('addTopicBtn');
    const selectedTopics = document.getElementById('selectedTopics');
    const topicsContainer = document.getElementById('topicsContainer');
    
    const speakerInput = document.getElementById('speakerInput');
    const addSpeakerBtn = document.getElementById('addSpeakerBtn');
    const selectedSpeakers = document.getElementById('selectedSpeakers');
    const speakersContainer = document.getElementById('speakersContainer');
    
    const podcastSearch = document.getElementById('podcastSearch');
    const searchPodcastBtn = document.getElementById('searchPodcastBtn');
    const podcastResults = document.getElementById('podcastResults');
    
    // Add topic function
    function addTopic(topic) {
        if (!topic.trim()) return;
        
        // Check if topic already exists
        const existingTopics = Array.from(selectedTopics.querySelectorAll('.topic-badge'))
            .map(badge => badge.dataset.topic);
        
        if (existingTopics.includes(topic)) return;
        
        // Create topic badge
        const topicBadge = document.createElement('span');
        topicBadge.className = 'topic-badge';
        topicBadge.dataset.topic = topic;
        topicBadge.innerHTML = `${topic} <i class="bi bi-x-circle remove-btn"></i>`;
        
        // Add remove functionality
        topicBadge.querySelector('.remove-btn').addEventListener('click', function() {
            topicBadge.remove();
            updateHiddenInputs();
        });
        
        selectedTopics.appendChild(topicBadge);
        topicInput.value = '';
        
        updateHiddenInputs();
    }
    
    // Add speaker function
    function addSpeaker(speaker) {
        if (!speaker.trim()) return;
        
        // Check if speaker already exists
        const existingSpeakers = Array.from(selectedSpeakers.querySelectorAll('.speaker-badge'))
            .map(badge => badge.dataset.speaker);
        
        if (existingSpeakers.includes(speaker)) return;
        
        // Create speaker badge
        const speakerBadge = document.createElement('span');
        speakerBadge.className = 'speaker-badge';
        speakerBadge.dataset.speaker = speaker;
        speakerBadge.innerHTML = `${speaker} <i class="bi bi-x-circle remove-btn"></i>`;
        
        // Add remove functionality
        speakerBadge.querySelector('.remove-btn').addEventListener('click', function() {
            speakerBadge.remove();
            updateHiddenInputs();
        });
        
        selectedSpeakers.appendChild(speakerBadge);
        speakerInput.value = '';
        
        updateHiddenInputs();
    }
    
    // Update hidden inputs for form submission
    function updateHiddenInputs() {
        // Update topics
        topicsContainer.innerHTML = '';
        const topics = Array.from(selectedTopics.querySelectorAll('.topic-badge'))
            .map(badge => badge.dataset.topic);
        
        topics.forEach(topic => {
            const input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'topics';
            input.value = topic;
            topicsContainer.appendChild(input);
        });
        
        // Update speakers
        speakersContainer.innerHTML = '';
        const speakers = Array.from(selectedSpeakers.querySelectorAll('.speaker-badge'))
            .map(badge => badge.dataset.speaker);
        
        speakers.forEach(speaker => {
            const input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'speakers';
            input.value = speaker;
            speakersContainer.appendChild(input);
        });
    }
    
    // Search for podcasts
    function searchPodcasts(query) {
        if (!query.trim()) return;
        
        // Show loading state
        podcastResults.style.display = 'block';
        const podcastList = podcastResults.querySelector('.podcast-list');
        podcastList.innerHTML = '<div class="text-center py-3"><div class="loading-spinner"></div><p class="mt-2">Searching podcasts...</p></div>';
        
        // Fetch podcasts from API
        fetch(`/api/podcasts?query=${encodeURIComponent(query)}`)
            .then(response => response.json())
            .then(data => {
                podcastList.innerHTML = '';
                
                if (data.length === 0) {
                    podcastList.innerHTML = '<div class="text-center py-3">No podcasts found. Try a different search term.</div>';
                    return;
                }
                
                data.forEach(podcast => {
                    const podcastItem = document.createElement('a');
                    podcastItem.href = '#';
                    podcastItem.className = 'list-group-item list-group-item-action d-flex align-items-center';
                    podcastItem.dataset.podcastId = podcast.id;
                    
                    const imageUrl = podcast.image || 'https://via.placeholder.com/50';
                    
                    podcastItem.innerHTML = `
                        <img src="${imageUrl}" alt="${podcast.title}" class="me-3" style="width: 50px; height: 50px; object-fit: cover; border-radius: 4px;">
                        <div>
                            <h6 class="mb-1">${podcast.title}</h6>
                            <p class="mb-0 small text-muted">${podcast.publisher || 'Unknown publisher'}</p>
                        </div>
                    `;
                    
                    podcastItem.addEventListener('click', function(e) {
                        e.preventDefault();
                        fetchPodcastSpeakers(podcast.id);
                    });
                    
                    podcastList.appendChild(podcastItem);
                });
            })
            .catch(error => {
                console.error('Error searching podcasts:', error);
                podcastList.innerHTML = '<div class="text-center py-3">Error searching podcasts. Please try again.</div>';
            });
    }
    
    // Fetch speakers from a podcast
    function fetchPodcastSpeakers(podcastId) {
        const podcastList = podcastResults.querySelector('.podcast-list');
        podcastList.innerHTML = '<div class="text-center py-3"><div class="loading-spinner"></div><p class="mt-2">Loading speakers...</p></div>';
        
        // Fetch speakers from API
        fetch(`/api/speakers?podcast_id=${encodeURIComponent(podcastId)}`)
            .then(response => response.json())
            .then(data => {
                podcastList.innerHTML = '';
                
                if (data.length === 0) {
                    podcastList.innerHTML = '<div class="text-center py-3">No speakers found for this podcast.</div>';
                    return;
                }
                
                const speakersHeader = document.createElement('div');
                speakersHeader.className = 'mb-2 mt-2';
                speakersHeader.innerHTML = '<h6>Select speakers from this podcast:</h6>';
                podcastList.appendChild(speakersHeader);
                
                data.forEach(speaker => {
                    const speakerItem = document.createElement('button');
                    speakerItem.type = 'button';
                    speakerItem.className = 'btn btn-outline-primary m-1';
                    speakerItem.textContent = speaker;
                    
                    speakerItem.addEventListener('click', function() {
                        addSpeaker(speaker);
                    });
                    
                    podcastList.appendChild(speakerItem);
                });
            })
            .catch(error => {
                console.error('Error fetching speakers:', error);
                podcastList.innerHTML = '<div class="text-center py-3">Error loading speakers. Please try again.</div>';
            });
    }
    
    // Add event listeners if elements exist
    if (addTopicBtn) {
        addTopicBtn.addEventListener('click', function() {
            addTopic(topicInput.value);
        });
    }
    
    if (topicInput) {
        topicInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                addTopic(topicInput.value);
            }
        });
    }
    
    if (addSpeakerBtn) {
        addSpeakerBtn.addEventListener('click', function() {
            addSpeaker(speakerInput.value);
        });
    }
    
    if (speakerInput) {
        speakerInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                addSpeaker(speakerInput.value);
            }
        });
    }
    
    if (searchPodcastBtn) {
        searchPodcastBtn.addEventListener('click', function() {
            searchPodcasts(podcastSearch.value);
        });
    }
    
    if (podcastSearch) {
        podcastSearch.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                searchPodcasts(podcastSearch.value);
            }
        });
    }
    
    // Add suggested topics
    document.querySelectorAll('.suggested-topic').forEach(topic => {
        topic.addEventListener('click', function() {
            addTopic(this.dataset.topic);
        });
    });
}
