import re
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from urllib.parse import urlparse

import spotipy
from spotipy.oauth2 import SpotifyOAuth

REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPES = "playlist-modify-private playlist-modify-public playlist-read-private"


def playlist_id(value):
    value = value.strip()
    if not value:
        return None
    match = re.search(r"(?:playlist/)?([A-Za-z0-9]{22})(?:[?/#]|$)", value)
    return match.group(1) if match else None


class PlaylistBuilder:
    def __init__(self, root):
        self.root = root
        self.root.title("Spotify Playlist Builder")
        self.root.geometry("900x650")
        self.root.minsize(700, 480)
        self.tracks = []
        self.client = None
        self.busy = False

        outer = ttk.Frame(root, padding=14)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="Spotify Playlist Builder", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Load playlists, choose tracks, then watch them get added one at a time.").pack(anchor="w", pady=(2, 12))

        auth = ttk.LabelFrame(outer, text="1. Spotify Developer app details", padding=10)
        auth.pack(fill="x")
        ttk.Label(auth, text="Client ID").grid(row=0, column=0, sticky="w")
        self.client_id = tk.StringVar()
        ttk.Entry(auth, textvariable=self.client_id, width=42).grid(row=0, column=1, padx=6, sticky="ew")
        ttk.Label(auth, text="Client Secret").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.client_secret = tk.StringVar()
        ttk.Entry(auth, textvariable=self.client_secret, show="*", width=42).grid(row=1, column=1, padx=6, pady=(6, 0), sticky="ew")
        auth.columnconfigure(1, weight=1)
        ttk.Label(auth, text="Redirect URI to add in Spotify Dashboard: " + REDIRECT_URI).grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))

        sources = ttk.LabelFrame(outer, text="2. Source playlist links (one per line)", padding=10)
        sources.pack(fill="x", pady=10)
        self.source_text = tk.Text(sources, height=4, wrap="word")
        self.source_text.pack(fill="x")
        ttk.Button(sources, text="Load tracks", command=self.load_tracks).pack(anchor="e", pady=(6, 0))

        listing = ttk.LabelFrame(outer, text="3. Choose tracks", padding=8)
        listing.pack(fill="both", expand=True)
        tools = ttk.Frame(listing)
        tools.pack(fill="x")
        ttk.Button(tools, text="Select all", command=self.select_all).pack(side="left")
        ttk.Button(tools, text="Clear selection", command=self.clear_selection).pack(side="left", padx=6)
        self.count_label = ttk.Label(tools, text="0 tracks loaded")
        self.count_label.pack(side="right")
        columns = ("artist", "source")
        self.tree = ttk.Treeview(listing, columns=columns, show="tree headings", selectmode="extended")
        self.tree.heading("#0", text="Track")
        self.tree.heading("artist", text="Artist")
        self.tree.heading("source", text="Source")
        self.tree.column("#0", width=330)
        self.tree.column("artist", width=220)
        self.tree.column("source", width=180)
        scroll = ttk.Scrollbar(listing, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True, pady=(6, 0))
        scroll.pack(side="right", fill="y", pady=(6, 0))

        bottom = ttk.LabelFrame(outer, text="4. Create your new playlist", padding=10)
        bottom.pack(fill="x", pady=(10, 0))
        self.playlist_name = tk.StringVar(value="Phonk x Rap — Mega Mix")
        ttk.Label(bottom, text="Playlist name").pack(side="left")
        ttk.Entry(bottom, textvariable=self.playlist_name, width=34).pack(side="left", padx=8)
        self.create_button = ttk.Button(bottom, text="Create & add selected tracks", command=self.create_playlist)
        self.create_button.pack(side="left")
        self.status = tk.StringVar(value="Ready.")
        ttk.Label(outer, textvariable=self.status).pack(anchor="w", pady=(8, 0))

    def get_client(self):
        cid = self.client_id.get().strip()
        secret = self.client_secret.get().strip()
        if not cid or not secret:
            raise ValueError("Enter your Spotify Client ID and Client Secret first.")
        return spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id=cid,
            client_secret=secret,
            redirect_uri=REDIRECT_URI,
            scope=SCOPES,
            open_browser=True,
            cache_path=".spotify_token_cache"
        ))

    def load_tracks(self):
        if self.busy:
            return
        links = [line.strip() for line in self.source_text.get("1.0", "end").splitlines() if line.strip()]
        ids = [(playlist_id(link), link) for link in links]
        if not ids or any(not pid for pid, _ in ids):
            messagebox.showerror("Playlist links", "Paste valid Spotify playlist links or 22-character playlist IDs, one per line.")
            return
        self.busy = True
        self.status.set("Connecting to Spotify and loading tracks…")
        threading.Thread(target=self._load_worker, args=(ids,), daemon=True).start()

    def _load_worker(self, ids):
        try:
            client = self.get_client()
            found = []
            seen = set()
            for pid, source in ids:
                offset = 0
                while True:
                    page = client.playlist_items(pid, limit=100, offset=offset)
                    for item in page.get("items", []):
                        track = item.get("track")
                        if not track or track.get("is_local") or not track.get("uri"):
                            continue
                        uri = track["uri"]
                        if uri in seen:
                            continue
                        seen.add(uri)
                        artists = ", ".join(a["name"] for a in track.get("artists", []))
                        found.append({"uri": uri, "name": track.get("name", "Unknown"), "artist": artists, "source": source})
                    if not page.get("next"):
                        break
                    offset += len(page.get("items", []))
            self.client = client
            self.root.after(0, lambda: self._show_tracks(found))
        except Exception as exc:
            error = str(exc)
            self.root.after(0, lambda err=error: self._failed(err))

    def _show_tracks(self, tracks):
        self.tracks = tracks
        for item in self.tree.get_children():
            self.tree.delete(item)
        for i, track in enumerate(tracks):
            self.tree.insert("", "end", iid=str(i), text=track["name"], values=(track["artist"], track["source"]))
        self.count_label.config(text=f"{len(tracks)} tracks loaded")
        self.status.set(f"Loaded {len(tracks)} unique tracks. Select the ones you want.")
        self.busy = False

    def _failed(self, error):
        self.busy = False
        self.status.set("Something went wrong.")
        messagebox.showerror("Spotify error", error)

    def select_all(self):
        self.tree.selection_set(self.tree.get_children())

    def clear_selection(self):
        self.tree.selection_remove(self.tree.selection())

    def create_playlist(self):
        if self.busy:
            return
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("No tracks selected", "Select at least one track first.")
            return
        name = self.playlist_name.get().strip()
        if not name:
            messagebox.showerror("Playlist name", "Enter a name for the new playlist.")
            return
        if not self.client:
            messagebox.showerror("Not connected", "Load your source playlists first.")
            return
        chosen = [self.tracks[int(i)]["uri"] for i in selected]
        self.busy = True
        self.create_button.config(state="disabled")
        self.status.set(f"Creating playlist, then adding {len(chosen)} tracks one by one…")
        threading.Thread(target=self._create_worker, args=(name, chosen), daemon=True).start()

    def _create_worker(self, name, uris):
        try:
            user = self.client.current_user()
            playlist = self.client.user_playlist_create(
                user["id"], name, public=False,
                description="Built with Spotify Playlist Builder."
            )
            total = len(uris)
            for index, uri in enumerate(uris, start=1):
                self.client.playlist_add_items(playlist["id"], [uri])
                self.root.after(0, lambda n=index, t=total: self.status.set(f"Added {n}/{t} tracks…"))
            url = playlist["external_urls"]["spotify"]
            self.root.after(0, lambda: self._finished(url, total))
        except Exception as exc:
            error = str(exc)
            self.root.after(0, lambda err=error: self._failed(err))
            self.root.after(0, lambda: self.create_button.config(state="normal"))

    def _finished(self, url, total):
        self.busy = False
        self.create_button.config(state="normal")
        self.status.set(f"Done — added {total} tracks.")
        messagebox.showinfo("Playlist created", f"Your playlist is ready!\n\n{url}")


if __name__ == "__main__":
    root = tk.Tk()
    app = PlaylistBuilder(root)
    root.mainloop()
