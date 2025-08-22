# Personalized Podcast Digest - User Flow Wireframe

## User Authentication Flow

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│   Landing Page  │────►│  Register Page  │────►│    Home Page    │
│                 │     │                 │     │                 │
└────────┬────────┘     └─────────────────┘     └────────┬────────┘
         │                                               │
         │            ┌─────────────────┐                │
         └───────────►│   Login Page    │────────────────┘
                      │                 │
                      └─────────────────┘
```

## Main Application Flow

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│    Home Page    │────►│  Preferences    │────►│    Playlist     │
│  (Authenticated)│     │      Page       │     │      Page       │
│                 │     │                 │     │                 │
└────────┬────────┘     └─────────────────┘     └────────┬────────┘
         │                                               │
         │                                               │
         │            ┌─────────────────┐                │
         └───────────►│  Logout (Nav)   │◄───────────────┘
                      │                 │
                      └─────────────────┘
```

## Detailed User Flow Description

### Authentication Flow:

1. **Landing Page**
   - Description: Entry point of the application
   - Components:
     - App title and description
     - Call-to-action buttons
       - "Register" (for new users)
       - "Login" (for returning users)
       - "How it Works" section explaining the app

2. **Register Page**
   - Description: New user registration
   - Components:
     - Registration form with:
       - Username field
       - Email field
       - Password field
       - Confirm password field
       - Register button
     - Link to Login page
   - Actions:
     - Form validation
     - Account creation
     - **Auto-login after registration** (NEW)
     - Redirect to Home page (NEW)

3. **Login Page**
   - Description: Existing user authentication
   - Components:
     - Login form with:
       - Username field
       - Password field
       - "Remember me" checkbox
       - Login button
     - Link to Registration page
   - Actions:
     - Authentication validation
     - Login success → Home page
     - Login failure → Error message

### Main Application Flow:

4. **Home Page (Authenticated)**
   - Description: Central hub for authenticated users
   - Components:
     - Navigation bar with user info and logout button
     - Welcome message with user name
     - Buttons to:
       - "Set Preferences" (if not yet set or to modify)
       - "View Playlist" (if preferences already set)
     - Brief tutorial on using the app

5. **Preferences Page**
   - Description: Set user's podcast preferences
   - Components:
     - Topics selection
       - List of popular topics
       - Custom topic input
     - Speakers selection
       - Search by podcast name
       - Speaker list from selected podcast
     - Save preferences button
   - Actions:
     - Save preferences to user profile
     - Redirect to Playlist page

6. **Playlist Page**
   - Description: Display personalized podcast segments
   - Components:
     - Audio player
     - List of podcast segments
       - Podcast title and image
       - Segment title/description
       - Duration
       - Topic/speaker relevance indicators
     - Refresh playlist button
   - Actions:
     - Play/pause/skip segments
     - Refresh playlist to get new content
     - View segment details

7. **Navigation Bar** (Present on all authenticated pages)
   - Components:
     - App logo/name (links to Home)
     - Links to Home, Preferences, Playlist
     - User profile section with:
       - Username
       - Logout button
   - Actions:
     - Navigation between app sections
     - Logout → Landing page
