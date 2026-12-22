
"""Safely import MovieLens movies into CineVault."""
import csv
import re
from pathlib import Path
from db import get_connection

DATA_FOLDER = Path(__file__).parent / "DATA"
MOVIES_FILE = DATA_FOLDER / "movies.csv"


def extract_year(title):
    match = re.search(r"\((\d{4})\)\s*$", title)
    return int(match.group(1)) if match else None


def clean_title(title):
    return re.sub(r"\s*\(\d{4}\)\s*$", "", title).strip()


def import_movies():
    if not MOVIES_FILE.exists():
        print("ERROR: DATA/movies.csv not found.")
        return

    connection = get_connection()
    cursor = connection.cursor()

    added = 0
    skipped = 0

    try:
        print("Starting MovieLens import...")

        with MOVIES_FILE.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:
                original_title = row["title"].strip()
                title = clean_title(original_title)
                genres = row["genres"].replace("|", ", ")
                year = extract_year(original_title)

                if not title:
                    skipped += 1
                    continue

                cursor.execute(
                    """
                    SELECT movie_id
                    FROM movies
                    WHERE LOWER(title) = LOWER(%s)
                    AND release_year <=> %s
                    LIMIT 1
                    """,
                    (title, year)
                )

                if cursor.fetchone():
                    skipped += 1
                else:
                    cursor.execute(
                        """
                        INSERT INTO movies
                        (title, genres, release_year)
                        VALUES (%s, %s, %s)
                        """,
                        (title, genres, year)
                    )
                    added += 1

                if (added + skipped) % 1000 == 0:
                    connection.commit()
                    print(
                        f"Processed: {added + skipped} | "
                        f"Added: {added} | Skipped: {skipped}"
                    )

        connection.commit()

        print("\nIMPORT FINISHED")
        print("Added:", added)
        print("Skipped:", skipped)

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    import_movies()
