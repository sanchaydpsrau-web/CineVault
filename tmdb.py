import os
import requests
from dotenv import load_dotenv

load_dotenv()

TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")

BASE_URL = "https://api.themoviedb.org/3"

HEADERS = {
    "accept": "application/json",
    "Authorization": f"Bearer {TMDB_ACCESS_TOKEN}"
}


def search_movie(title, year=None):
    params = {"query": title}

    if year:
        params["year"] = year

    response = requests.get(
        f"{BASE_URL}/search/movie",
        headers=HEADERS,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        return None

    movie = results[0]

    poster_path = movie.get("poster_path")

    movie["poster_url"] = (
        f"https://image.tmdb.org/t/p/w500{poster_path}"
        if poster_path else None
    )

    return movie
if __name__ == "__main__":
    movie = search_movie("Inception", 2010)

    if movie:
        print("TMDB FOUND:", movie.get("title"))
        print("TMDB ID:", movie.get("id"))
        print("POSTER:", movie.get("poster_path"))
        print("OVERVIEW:", movie.get("overview"))
    else:
        print("MOVIE NOT FOUND")    