
import time
import requests

from db import get_connection
from tmdb import search_movie


# TEST MODE: Start with only 10 movies.
# Change to None later to process all remaining movies.
TEST_LIMIT = 100

DELAY = 0.5


def bulk_update_posters():

    connection = None
    cursor = None

    updated = 0
    failed = 0
    no_poster = 0

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT movie_id, title, release_year
            FROM movies
            WHERE poster_path IS NULL
               OR poster_path = ''
            ORDER BY movie_id
        """

        if TEST_LIMIT is not None:
            sql += f" LIMIT {int(TEST_LIMIT)}"

        cursor.execute(sql)
        movies = cursor.fetchall()

        total = len(movies)

        print("\n" + "=" * 50)
        print("          CINEVAULT BULK POSTER UPDATER")
        print("=" * 50)
        print("Movies selected:", total)
        print("=" * 50)

        for index, movie in enumerate(movies, start=1):

            movie_id = movie["movie_id"]
            title = movie["title"]
            year = movie.get("release_year")

            print(f"\n[{index}/{total}] Searching: {title}")

            try:
                tmdb_data = search_movie(title, year)

                if not tmdb_data:
                    print("NOT FOUND on TMDB")
                    failed += 1
                    continue

                poster_path = tmdb_data.get("poster_path")

                if not poster_path:
                    print("Movie found, but no poster available.")
                    no_poster += 1
                    continue

                cursor.execute(
                    """
                    UPDATE movies
                    SET tmdb_id = %s,
                        poster_path = %s,
                        overview = %s,
                        release_date = %s,
                        backdrop_path = %s
                    WHERE movie_id = %s
                    """,
                    (
                        tmdb_data.get("id"),
                        poster_path,
                        tmdb_data.get("overview"),
                        tmdb_data.get("release_date") or None,
                        tmdb_data.get("backdrop_path"),
                        movie_id
                    )
                )

                connection.commit()

                updated += 1

                print("POSTER SAVED:", title)

            except (requests.RequestException, Exception) as error:

                connection.rollback()
                failed += 1

                print("ERROR:", str(error))

            time.sleep(DELAY)

        print("\n" + "=" * 50)
        print("             UPDATE SUMMARY")
        print("=" * 50)
        print("Movies checked:", total)
        print("Posters saved:", updated)
        print("Not found / errors:", failed)
        print("Without available poster:", no_poster)
        print("=" * 50)

    except Exception as error:
        print("\nDATABASE ERROR:", str(error))

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


if __name__ == "__main__":
    bulk_update_posters()
