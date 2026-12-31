# Spotify Playlist Builder

A lightweight Windows desktop app that loads tracks from Spotify playlists, lets you select the tracks you want, and creates a **new private playlist** by adding each selected track individually. The app does not modify your source playlists.

## Requirements

- Windows 10/11 with Python 3.10 or newer
- A Spotify account
- A Spotify Developer app (Client ID and Client Secret)

## Setup

1. Install Python from https://www.python.org/downloads/ if it is not already installed. During setup, enable **Add Python to PATH** if available.
2. Download or clone this repository.
3. Open the project folder in File Explorer.
4. Double-click `run.bat`. It installs the small dependency and launches the app.
5. Create a Spotify app in the Spotify Developer Dashboard: https://developer.spotify.com/dashboard
6. In the app settings, add this exact Redirect URI:
   `http://127.0.0.1:8888/callback`
7. Copy the app's Client ID and Client Secret into the desktop app. Never share the secret or commit it to GitHub.

## Use

1. Paste Spotify playlist links, one per line.
2. Click **Load tracks** and sign in to Spotify in the browser when prompted.
3. Select the tracks you want (Ctrl/Shift selection works; use Select all if desired).
4. Give the new playlist a name.
5. Click **Create & add selected tracks**. The progress line updates after each individual track is added.

The new playlist is private by default. Duplicate tracks across source playlists are automatically removed from the list.

## Notes

- Spotify API access and endpoint availability are controlled by Spotify and may change. If Spotify rejects an operation, the app displays the error.
- Some playlists may be unavailable because of their privacy or account permissions.
- The app stores its OAuth token cache locally in `.spotify_token_cache`; do not share that file.
- This project is a starter version: it does not yet include pause/resume or automatic playlist-length targeting.
