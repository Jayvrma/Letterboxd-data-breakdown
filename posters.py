"""Film posters from The Movie Database (TMDB).

The API key is read from Streamlit secrets (TMDB_API_KEY): locally from
.streamlit/secrets.toml, which git ignores; on Streamlit Cloud from the app's Secrets settings.
Without a key, or if a film isn't found, posterUrl returns None and the game shows a plain card."""
import json
import os
import re
import urllib.parse
import urllib.request
import streamlit as st

SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
IMAGE_URL = "https://image.tmdb.org/t/p/w342"   # 342px wide: sharp at the game's card size
SAFE_PATH = re.compile(r"^/[A-Za-z0-9_\-]+\.(jpg|jpeg|png|webp)$")  # goes into CSS, so nothing else


def _apiKey():
    try:
        key = st.secrets.get("TMDB_API_KEY")
    except Exception:   # no secrets file at all
        key = None
    return key or os.environ.get("TMDB_API_KEY")


def _search(key, name, yearParam, year):
    params = {"api_key": key, "query": name, "include_adult": "false"}
    if yearParam:
        params[yearParam] = year
    with urllib.request.urlopen(f"{SEARCH_URL}?{urllib.parse.urlencode(params)}", timeout=5) as r:
        return json.load(r).get("results") or []


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=5000)
def _posterPath(key, name, year):
    """Poster path for the best match, trying the exact release year first, then looser searches.
    A network error raises, and Streamlit doesn't cache errors, so the next call tries again."""
    for yearParam in ("primary_release_year", "year", None):
        for film in _search(key, name, yearParam, year):
            path = film.get("poster_path")
            if path and SAFE_PATH.match(path):
                return path
    return None


def posterUrl(name, year):
    key = _apiKey()
    if not key:
        return None
    try:
        path = _posterPath(key, name, year)
    except Exception:   # TMDB down, slow or refusing the key: show the plain card
        return None
    return IMAGE_URL + path if path else None
