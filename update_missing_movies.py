
import re
import time
import unicodedata
import requests

from db import get_connection
from tmdb import tmdb_request

BATCH_SIZE = 20


# -----------------------------------------
# TITLE NORMALIZATION
# -----------------------------------------

def normalize_title(title):
    title = (title or "").lower().strip()

    # Make "&" and "and" equivalent
    title = title.replace("&", " and ")

    # Handle titles such as "Browning Version, The"
    match = re.search(r",\s*(the|a|an)$", title)
    if match:
        article = match.group(1)
        title = re.sub(r",\s*(the|a|an)$", "", title)
        title = article + " " + title

    # Remove accents
    title = unicodedata.normalize("NFKD", title)
    title = "".join(
        char for char in title
        if not unicodedata.combining(char)
    )

    # Ignore punctuation and spaces
    return re.sub(r"[^a-z0-9]", "", title)


# -----------------------------------------
# ALTERNATE TITLE EXTRACTION
# -----------------------------------------

def get_title_variants(title):
    title = re.sub(
        r"\s*\(\d{4}\)\s*$",
        "",
        title or ""
    ).strip()

    variants = []

    # Extract a trailing parenthetical title
    match = re.search(r"\s*\(([^()]*)\)\s*$", title)

    if match:
        alternate = match.group(1).strip()

        main_title = title[:match.start()].strip()

        alternate = re.sub(
            r"^a\.k\.a\.\s*",
            "",
            alternate,
            flags=re.I
        )

        if main_title:
            variants.append(main_title)

        if alternate:
            variants.append(alternate)

    else:
        variants.append(title)

    # Remove duplicate variants
    return list(dict.fromkeys(variants))


# -----------------------------------------
# SEARCH TMDB AND VERIFY MATCH
# -----------------------------------------

def find_safe_match(title, year):

    for search_title in get_title_variants(title):

        params = {
            "query": search_title,
            "include_adult": "false"
        }

        if year:
            params["year"] = int(year)

        data = tmdb_request("search/movie", params)
        results = data.get("results", [])

        # If year-filtered search finds nothing,
        # retry without the year filter.
        if not results and year:
            params.pop("year")
            data = tmdb_request("search/movie", params)
            results = data.get("results", [])

        valid_matches = []

        for result in results:

            tmdb_title = result.get("title", "")
            original_title = result.get("original_title", "")

            # Require an exact normalized title match
            title_matches = (
                normalize_title(search_title)
                == normalize_title(tmdb_title)
                or
                normalize_title(search_title)
                == normalize_title(original_title)
            )

            if not title_matches:
                continue

            tmdb_year = (
                result.get("release_date") or ""
            )[:4]

            # Require the exact year when available
            if year and tmdb_year != str(year):
                continue

            valid_matches.append(result)

        if valid_matches:

            # Prefer the most popular exact match
            valid_matches.sort(
                key=lambda item: item.get("popularity", 0),
                reverse=True
            )

            return valid_matches[0]

    return None


# -----------------------------------------
# UPDATE MOVIES
# -----------------------------------------

def update_movies():

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    matched = 0
    not_found = 0
    duplicates = 0

    try:

        cursor.execute("""
            SELECT movie_id, title, release_year
            FROM movies
            WHERE tmdb_id IS NULL
            ORDER BY movie_id
            LIMIT %s
        """, (BATCH_SIZE,))

        movies = cursor.fetchall()

        print("Movies selected:", len(movies))

        for movie in movies:

            title = movie["title"]
            year = movie["release_year"]

            try:

                result = find_safe_match(title, year)

                if not result:
                    print("NOT FOUND:", title)
                    not_found += 1
                    continue

                tmdb_id = result.get("id")

                if not tmdb_id:
                    print("NO TMDB ID:", title)
                    not_found += 1
                    continue

                # Prevent assigning an ID already in use
                cursor.execute("""
                    SELECT movie_id, title
                    FROM movies
                    WHERE tmdb_id = %s
                      AND movie_id != %s
                    LIMIT 1
                """, (tmdb_id, movie["movie_id"]))

                existing = cursor.fetchone()

                if existing:
                    print(
                        "DUPLICATE SKIPPED:",
                        title,
                        "already used by",
                        existing["title"]
                    )
                    duplicates += 1
                    continue

                cursor.execute("""
                    UPDATE movies
                    SET tmdb_id = %s,
                        poster_path = %s,
                        overview = %s,
                        release_date = %s,
                        backdrop_path = %s
                    WHERE movie_id = %s
                      AND tmdb_id IS NULL
                """, (
                    tmdb_id,
                    result.get("poster_path"),
                    result.get("overview"),
                    result.get("release_date") or None,
                    result.get("backdrop_path"),
                    movie["movie_id"]
                ))

                if cursor.rowcount:
                    matched += 1

                    print(
                        "MATCHED:",
                        title,
                        "->",
                        result.get("title")
                    )

                connection.commit()

                time.sleep(0.4)

            except requests.exceptions.RequestException as error:

                connection.rollback()

                print("NETWORK ERROR:", title, error)
                print("Stopping batch. Run again later.")
                break

            except Exception as error:

                connection.rollback()

                print("ERROR:", title, error)
                break

        print("\nBATCH COMPLETE")
        print("Matched:", matched)
        print("Not found:", not_found)
        print("Duplicate IDs skipped:", duplicates)

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    update_movies()
