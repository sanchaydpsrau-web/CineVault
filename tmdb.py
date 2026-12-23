
import os
import re
import time
import requests
from dotenv import load_dotenv

load_dotenv()

TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")

BASE_URL = "https://api.themoviedb.org/3"
IMAGE_URL = "https://image.tmdb.org/t/p/"

HEADERS = {
    "accept": "application/json",
    "Authorization": f"Bearer {TMDB_ACCESS_TOKEN}"
}


# -----------------------------------------
# TMDB REQUEST WITH AUTOMATIC RETRIES
# -----------------------------------------

def tmdb_request(endpoint, params=None):

    if not TMDB_ACCESS_TOKEN:
        raise ValueError("TMDB_ACCESS_TOKEN is missing from .env")

    last_error = None

    for attempt in range(4):

        try:
            response = requests.get(
                f"{BASE_URL}/{endpoint}",
                headers=HEADERS,
                params=params,
                timeout=(10, 30)
            )

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as error:

            last_error = error

            print(
                f"TMDB connection attempt "
                f"{attempt + 1}/4 failed: {error}"
            )

            if attempt < 3:
                time.sleep(2 ** attempt)

    raise last_error


# -----------------------------------------
# MOVIE SEARCH
# -----------------------------------------

def search_movie(title, year=None):

    clean_title = re.sub(
        r"\s*\(\d{4}\)\s*$",
        "",
        title
    ).strip()

    params = {
        "query": clean_title
    }

    if year:
        params["year"] = year

    data = tmdb_request(
        "search/movie",
        params
    )

    results = data.get("results", [])

    if not results and year:

        params.pop("year", None)

        data = tmdb_request(
            "search/movie",
            params
        )

        results = data.get("results", [])

    if not results:
        return None

    movie = results[0]

    movie["poster_url"] = get_poster_url(
        movie.get("poster_path")
    )

    return movie


# -----------------------------------------
# COMPLETE MOVIE DETAILS
# -----------------------------------------

def get_movie_full_details(tmdb_id):

    return tmdb_request(
        f"movie/{tmdb_id}",
        {
            "append_to_response": "credits,videos,similar"
        }
    )


# -----------------------------------------
# PERSON SEARCH
# -----------------------------------------

def search_person(name):

    data = tmdb_request(
        "search/person",
        {
            "query": name
        }
    )

    results = data.get("results", [])

    if not results:
        return None

    return results[0]


# -----------------------------------------
# PERSON DETAILS
# -----------------------------------------

def get_person_details(person_id):

    return tmdb_request(
        f"person/{person_id}"
    )


def get_person_credits(person_id):

    return tmdb_request(
        f"person/{person_id}/combined_credits"
    )


def get_person_full_details(person_id):

    return tmdb_request(
        f"person/{person_id}",
        {
            "append_to_response": "movie_credits,tv_credits"
        }
    )


# -----------------------------------------
# IMAGE URL FUNCTIONS
# -----------------------------------------

def get_poster_url(path, size="w500"):

    if not path:
        return None

    return f"{IMAGE_URL}{size}{path}"


def get_backdrop_url(path, size="original"):

    if not path:
        return None

    return f"{IMAGE_URL}{size}{path}"


def get_profile_url(path, size="w500"):

    if not path:
        return None

    return f"{IMAGE_URL}{size}{path}"


# -----------------------------------------
# TEST
# -----------------------------------------

if __name__ == "__main__":

    movie = search_movie("Inception", 2010)

    if movie:

        print("MOVIE:", movie.get("title"))
        print("TMDB ID:", movie.get("id"))
        print("POSTER:", movie.get("poster_path"))

        details = get_movie_full_details(
            movie["id"]
        )

        cast = details.get(
            "credits", {}
        ).get("cast", [])

        print("CAST MEMBERS:", len(cast))

    else:

        print("MOVIE NOT FOUND")
