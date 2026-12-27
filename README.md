# StreamHUB Browser v1.1.0 🎬🍿

StreamHUB Browser is the browser-based companion to the StreamHUB Windows desktop app. It stays a regular Django website: run the development server and use StreamHUB in your desktop browser. Both projects are aligned to version **1.1.0**.

---

## 🌟 Key Features

- **Dynamic Content Filtering:** Switch seamlessly between **All Content**, **Movies Only**, and **TV Series Only** directly from the home dashboard.
- **Anime Catalog:** Browse Japanese anime series and movies, top-rated titles, and anime-specific genres; filter results by series or movie.
- **Anime Playback:** Use AniList title matching, multiple anime stream providers, and persistent SUB/DUB audio preference.
- **Genre & Search Browsing:** Filter content with movie-, TV-, and anime-specific genres, or search titles with live suggestions.
- **Hero Title Showcase:** Highlights top trending titles with high-resolution backdrops and direct watch access.
- **Continuous / Infinite Scrolling:** Dynamically loads additional title pages as the user scrolls without requiring manual page reloads.
- **Interactive Watch Page & Multi-Server Streaming:**
  - Multi-server embed selection for reliability.
  - Interactive Season & Episode selector for TV series.
  - Complete media overview and rating stats.
- **Actor & Crew Profiles:** Detailed actor biography, department information, and a grid of top-rated known works.
- **Local Watchlist:** Save favorite movies and TV shows directly to your browser's local storage for easy access later.
- **Continue Watching:** Keep a browser-local history of recently opened movies, shows, and anime, including the last selected season and episode.
- **Theater Controls:** Expand the player with Wide Mode or use the browser's Fullscreen API.
- **Modern Glassmorphic UI:** Clean, dark-mode design with smooth animations, ambient light accents, and responsive layout built with Tailwind CSS.
- **Updated Browser Branding:** Uses the supplied StreamHUB icon and banner for the site favicon, navigation, and empty-watchlist state.

The browser version does not include Electron packaging, Windows app auto-updates, app-data storage, or the desktop app's network-level anti-ad shield. Browser pop-up behavior is controlled by the browser, not this website.

---

## 🖼️ Screenshots

<table>
  <tr>
    <td align="center">
      <b>Home Dashboard & Content Filter</b><br/>
      <img src="screenshots/home.png.png" width="450" alt="Home Showcase">
    </td>
    <td align="center">
      <b>Title Detail & Streaming Player</b><br/>
      <img src="screenshots/watch.png.png" width="450" alt="Watch Screen">
    </td>
  </tr>
  <tr>
    <td align="center">
      <b>Actor Profile & Filmography</b><br/>
      <img src="screenshots/actor.png.png" width="450" alt="Actor Page">
    </td>
    <td align="center">
      <b>Personal Watchlist</b><br/>
      <img src="screenshots/watchlist.png.png" width="450" alt="Watchlist Screen">
    </td>
  </tr>
</table>

---

## 🛠️ Tech Stack

- **Backend:** Python, Django
- **Frontend:** HTML5, Tailwind CSS, JavaScript (ES6)
- **External API:** TMDB (The Movie Database) API
- **Database:** SQLite3 (Django Default)
- **State Management:** Client-Side Browser `localStorage` (Watchlist)
- **Anime Metadata:** AniList GraphQL API

---

## 🚀 Step-by-Step Setup Instructions

Follow these step-by-step instructions to get StreamHub running on your local development environment.

### 1. Prerequisites
Ensure you have the following installed on your machine:
- **Python 3.10+** (Verify by running `python --version` or `python3 --version` in terminal)
- **Git** (Verify by running `git --version`)
- **pip** (Python package installer)

---

### 2. Clone the Repository
Open your terminal or command prompt and clone the project:

```bash
git clone [https://github.com/MrNoBody0402/StreamHUB.git](https://github.com/MrNoBody0402/StreamHUB.git)
cd StreamHUB
```

---

### 3. Create & Activate a Virtual Environment
Isolate project dependencies using a virtual environment.

On Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

On macOS / Linux:
```
python3 -m venv venv
source venv/bin/activate
```

---

### 4. Install Dependencies
Install all required Python packages:

```bash
pip install django requests
```
(Or if using a requirements file:)
```bash
pip install -r requirements.txt
```

---

### 5. Run Database Migrations
Set up Django's internal database tables:
```bash
python manage.py migrate
```
---

### 6. Start the Development Server
Launch the application locally:

```bash
python manage.py runserver
```

Open your web browser and visit:
[http://127.0.0.1:8000/](http://127.0.0.1:8000/)

---

### 📁 Project Structure
```
StreamHUB/
│
├── catalog/                          # Core Application
│   ├── templates/                    # HTML Templates
│   │   └── catalog/
│   │       ├── actor.html            # Actor profile & filmography view
│   │       ├── anime.html            # Anime catalog and genre filters
│   │       ├── _media_card.html      # Reusable anime title card
│   │       ├── base.html             # Main layout with header & navigation
│   │       ├── home.html             # Dashboard with filters & grid layout
│   │       ├── watch.html            # Embed video player & episode loader
│   │       └── watchlist.html        # Client-side saved titles page
│   │
│   ├── static/catalog/               # Browser favicon, icon, and banner assets
│   │   ├── icon.png
│   │   └── icon_banner.png
│   ├── admin.py                      # Admin configuration
│   ├── apps.py                       # App configuration
│   ├── context_processors.py         # Type-aware navigation genres
│   ├── models.py                     # Data models
│   ├── services.py                   # TMDB and AniList data services
│   ├── tests.py                      # Tests
│   ├── urls.py                       # Application URL routing
│   └── views.py                      # View logic & context rendering
│
├── screenshots/                      # Preview images for documentation
│   ├── actor.png.png
│   ├── home.png.png
│   ├── watch.png.png
│   └── watchlist.png.png
│
├── streamhub/                        # Django Project Settings
│   ├── settings.py                   # App configuration & settings
│   ├── urls.py                       # Root route management
│   └── wsgi.py
│
├── db.sqlite3                        # Database file
├── manage.py                         # CLI tool for Django
└── README.md                         # Documentation
```
