# YouTubeRecap

A personalized YouTube Wrapped experience built from your Google Takeout viewing history.

YouTubeRecap transforms your YouTube activity into an interactive analytics dashboard and a cinematic annual recap, inspired by Spotify Wrapped and the current Youtube Recap.

## Features

- Annual and all-time viewing statistics
- Estimated watch time
- Top creators by views and estimated viewing time
- Favorite video categories
- Most rewatched videos
- Monthly and hourly viewing patterns
- Estimated viewing sessions
- Interactive analytics dashboard
- Animated Wrapped slideshow
- Advertisement filtering
- Cached YouTube video metadata
- Local processing of personal viewing history

## Getting Started

### 1. Download YouTubeRecap

Download the source code from the [GitHub repository](https://github.com/Dantekam/YouTubeRecap).

Once published, versioned releases will be available on the [Releases page](https://github.com/Dantekam/YouTubeRecap/releases).

Alternatively, clone the repository:

```bash
git clone https://github.com/Dantekam/YouTubeRecap.git
cd YouTubeRecap
```

### 2. Install Python

Download and install [Python](https://www.python.org/downloads/).

Python 3.11 is recommended.

On Windows, select **Add Python to PATH** during installation if that option is available.

### 3. Export Your YouTube History

1. Visit [Google Takeout](https://takeout.google.com/).
2. Select **Deselect all**.
3. Locate and select **YouTube and YouTube Music**.
4. Under the included data options, select your history.
5. Ensure the history export format is HTML.
6. Create your export.
7. Download and extract the archive.
8. Locate `watch-history.html`.
9. Copy it into the YouTubeRecap project folder.

You may also retain `search-history.html` for future search analytics support.

### 4. Create a YouTube API Key

1. Visit the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project.
3. Open **APIs & Services → Library**.
4. Search for **YouTube Data API v3**.
5. Enable the API.
6. Navigate to **APIs & Services → Credentials**.
7. Select **Create credentials → API key**.
8. Restrict the key to YouTube Data API v3.

Create a file named `.env` in the project folder containing:

```env
YOUTUBE_API_KEY=your_api_key_here
```

Never share or publicly commit your API key.

### 5. Install Dependencies

Open a terminal in the project folder.

**Windows:**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**macOS/Linux:**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### 6. Process Your Viewing History

**Windows:**

```powershell
.\.venv\Scripts\python.exe main.py
```

**macOS/Linux:**

```bash
.venv/bin/python main.py
```

The initial run may take several minutes depending on the size of your viewing history.

Video metadata is cached locally, allowing subsequent runs to reuse previously retrieved information.

### 7. Generate Your Recap

**Windows:**

```powershell
.\.venv\Scripts\python.exe dashboard.py
start wrapped.html
```

**macOS/Linux:**

```bash
.venv/bin/python dashboard.py
```

Open the generated `wrapped.html` file in your preferred browser.

## Understanding Watch Time

Google Takeout does not provide exact playback duration for individual viewing events. YouTubeRecap therefore estimates watch time using video durations and timestamps.

Three metrics are available:

- **Estimated watch time:** A modeled estimate using viewing gaps and completion assumptions.
- **Conservative proxy:** Time estimated from closely spaced viewing events.
- **Full content duration:** The combined duration of videos with available metadata, not actual watch time.

By default, session-ending videos use a 50% completion assumption, capped at 60 minutes.

This assumption can be customized:

```bash
python main.py --completion 0.75
```

All watch-time statistics are estimates and may overestimate or underestimate actual viewing.

## Privacy

Your viewing history, API credentials, metadata cache, and generated analytics are stored locally.

The application requests video metadata from the YouTube Data API using video IDs. It does not upload your complete viewing history to an application server.

Personal data files are excluded from Git through `.gitignore`.

## Technologies

- Python
- YouTube Data API v3
- Beautiful Soup
- Requests
- HTML
- CSS
- JavaScript
- Google Takeout

## Disclaimer

YouTubeRecap is an independent personal project and is not affiliated with, endorsed by, or sponsored by YouTube, Google, or Spotify.
