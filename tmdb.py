
import os
import re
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


def tmdb_request(endpoint, params=None):
    if not TMDB_ACCESS_TOKEN:
        raise ValueError("TMDB_ACCESS_TOKEN is missing from .env")

    response = requests.get(
        f"{BASE_URL}/{endpoint}",
        headers=HEADERS,
        params=params,
        timeout=20
    )

    response.raise_for_status()
    return response.json()


# ---------------- MOVIE FUNCTIONS ----------------

def search_movie(title, year=None):
    clean_title = re.sub(
        r"\s*\(\d{4}\)\s*$",
        "",
        title
    ).strip()

    params = {"query": clean_title}

    if year:
        params["year"] = year

    data = tmdb_request("search/movie", params)
    results = data.get("results", [])

    if not results and year:
        params.pop("year", None)
        data = tmdb_request("search/movie", params)
        results = data.get("results", [])

    if not results:
        return None

    movie = results[0]
    movie["poster_url"] = get_poster_url(
        movie.get("poster_path")
    )

    return movie


def get_movie_full_details(tmdb_id):
    return tmdb_request(
        f"movie/{tmdb_id}",
        {
            "append_to_response": "credits,videos,similar"
        }
    )


# ---------------- ACTOR / PERSON FUNCTIONS ----------------

def search_person(name):
    data = tmdb_request(
        "search/person",
        {"query": name}
    )

    results = data.get("results", [])

    if not results:
        return None

    return results[0]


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


# ---------------- IMAGE FUNCTIONS ----------------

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


# ---------------- TEST ----------------

if __name__ == "__main__":

    movie = search_movie("Inception", 2010)

    if movie:
        print("MOVIE:", movie.get("title"))
        print("TMDB ID:", movie.get("id"))

        details = get_movie_full_details(movie["id"])

        print("CAST:", len(
            details.get("credits", {}).get("cast", [])
        ))

        cast = details.get("credits", {}).get("cast", [])

        if cast:
            person_id = cast[0]["id"]

            person = get_person_full_details(person_id)

            print("\nPERSON:", person.get("name"))
            print("BIOGRAPHY:", person.get("biography"))
            print("BIRTHDAY:", person.get("birthday"))
            print("PROFILE:", get_profile_url(
                person.get("profile_path")
            ))

            movie_credits = person.get(
                "movie_credits", {}
            ).get("cast", [])

            tv_credits = person.get(
                "tv_credits", {}
            ).get("cast", [])

            print("MOVIE CREDITS:", len(movie_credits))
            print("TV CREDITS:", len(tv_credits))

    else:
        print("MOVIE NOT FOUND")
