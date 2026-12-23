import csv
import io
from dataclasses import dataclass
from typing import Optional

@dataclass
class Movie:
    date:str
    name:str
    year:int
    url:str
    rating:Optional[float] = None

def readMovies(file):
    """Read one Letterboxd export CSV (watched.csv, ratings.csv, ...) into Movies.
    Columns are looked up by header name, so the Rating column is picked up when present."""
    movies= []
    content= file.getvalue().decode('utf-8-sig')
    reader = csv.DictReader(io.StringIO(content))
    if not {'Date', 'Name', 'Year', 'Letterboxd URI'} <= set(reader.fieldnames or []):
        raise ValueError(f'{file.name} is missing the expected columns')
    for row in reader:
        if not row.get('Year'):
            continue
        rating = row.get('Rating')
        movies.append(Movie(row['Date'], row['Name'], int(row['Year']), row['Letterboxd URI'],
                            float(rating) if rating else None))
    return movies

MAX_FILMS = 100_000  # far more than any real account; stops runaway parsing

class DataError(ValueError):
    """The upload can't be used; the message is safe to show to the user."""

def _baseName(file):
    return file.name.replace('\\', '/').rsplit('/', 1)[-1].lower()

def _depth(file):
    return file.name.replace('\\', '/').count('/')

def findExportFile(files, name):
    """The file called `name` nearest the top of the uploaded folder, or None.
    (The export's deleted/ and orphaned/ subfolders can hold files with the same names.)"""
    matches = [f for f in files if _baseName(f) == name]
    return min(matches, key=_depth) if matches else None

@dataclass
class Profile:
    username:str
    displayName:str

def getProfile(files):
    """The account's username and name from the export's profile.csv, or None if it's missing.
    (The export has no profile picture.)"""
    if not isinstance(files, (list, tuple)):
        files = [files]
    profileFile = findExportFile(files, 'profile.csv')
    if profileFile is None:
        return None
    try:
        row = next(csv.DictReader(io.StringIO(profileFile.getvalue().decode('utf-8-sig'))), None)
    except (UnicodeDecodeError, csv.Error):
        return None
    if not row or not row.get('Username'):
        return None
    username = row['Username'].strip()
    fullName = f"{row.get('Given Name') or ''} {row.get('Family Name') or ''}".strip()
    return Profile(username, fullName or username)

@dataclass
class Review:
    name:str
    year:int
    text:str
    rating:Optional[float] = None

def getReviews(files):
    """Reviews with text from the export's reviews.csv; empty if the file is missing or unreadable."""
    if not isinstance(files, (list, tuple)):
        files = [files]
    reviewsFile = findExportFile(files, 'reviews.csv')
    if reviewsFile is None:
        return []
    reviews = []
    try:
        for row in csv.DictReader(io.StringIO(reviewsFile.getvalue().decode('utf-8-sig'))):
            text = (row.get('Review') or '').strip()
            if not text or not row.get('Name') or not (row.get('Year') or '').isdigit():
                continue
            rating = row.get('Rating')
            reviews.append(Review(row['Name'], int(row['Year']), text, float(rating) if rating else None))
            if len(reviews) >= MAX_FILMS:
                break
    except (UnicodeDecodeError, csv.Error, ValueError):
        return []
    return reviews

def getMovieList(files):
    """Build one film list from an uploaded Letterboxd export folder.
    Only watched.csv and ratings.csv are read: the folder also holds the watchlist,
    likes and lists, which aren't films you've watched."""
    if not isinstance(files, (list, tuple)):
        files = [files]
    watchedFile = findExportFile(files, 'watched.csv')
    ratingsFile = findExportFile(files, 'ratings.csv')
    if watchedFile is None:
        raise DataError("Couldn't find watched.csv. Upload the whole folder you unzipped from your Letterboxd export.")
    byFilm = {}
    # watched.csv first, so each film's date comes from it
    for file in [watchedFile, ratingsFile]:
        if file is None:
            continue
        try:
            movies = readMovies(file)
        except (KeyError, ValueError, UnicodeDecodeError, csv.Error):
            raise DataError(f"{file.name} doesn't look like a Letterboxd export file.")
        for movie in movies:
            key = (movie.name, movie.year)
            existing = byFilm.get(key)
            if existing is None:
                byFilm[key] = movie
            elif existing.rating is None and movie.rating is not None:
                existing.rating = movie.rating
            if len(byFilm) > MAX_FILMS:
                raise DataError(f"That's more than {MAX_FILMS:,} films, which is more than this app handles.")
    return list(byFilm.values())
