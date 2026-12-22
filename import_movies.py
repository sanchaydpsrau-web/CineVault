"""Import MovieLens movies.csv and optional ratings.csv into MySQL."""
import csv
import re
import sys
from pathlib import Path
from db import get_connection

def extract_year(title):
    match = re.search(r"\((\d{4})\)\s*$", title)
    return int(match.group(1)) if match else None

def load_average_ratings(ratings_path):
    totals = {}
    counts = {}
    if not ratings_path.exists():
        return {}
    with ratings_path.open("r", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            movie_id = int(row["movieId"])
            rating = float(row["rating"])
            totals[movie_id] = totals.get(movie_id, 0) + rating
            counts[movie_id] = counts.get(movie_id, 0) + 1
    return {movie_id: round(totals[movie_id] / counts[movie_id], 1)
            for movie_id in totals}

def import_movies(folder):
    movies_path = folder / "movies.csv"
    ratings_path = folder / "ratings.csv"
    if not movies_path.exists():
        print("ERROR: movies.csv was not found.")
        print("Place movies.csv inside the data folder, then run this script again.")
        sys.exit(1)

    ratings = load_average_ratings(ratings_path)
    connection = get_connection()
    cursor = connection.cursor()
    inserted = 0
    try:
        with movies_path.open("r", encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                movie_id = int(row["movieId"])
                title = row["title"].strip()
                genres = row["genres"].replace("|", ", ")
                year = extract_year(title)
                rating = ratings.get(movie_id)
                cursor.execute(
                    """INSERT INTO movies
                       (movie_id, title, genres, release_year, average_rating)
                       VALUES (%s, %s, %s, %s, %s)
                       ON DUPLICATE KEY UPDATE
                         title=VALUES(title), genres=VALUES(genres),
                         release_year=VALUES(release_year),
                         average_rating=VALUES(average_rating)""",
                    (movie_id, title, genres, year, rating)
                )
                inserted += 1
                if inserted % 1000 == 0:
                    connection.commit()
                    print(f"Processed {inserted} movies...")
        connection.commit()
        print(f"SUCCESS: imported/updated {inserted} movie records.")
    finally:
        cursor.close()
        connection.close()

if __name__ == "__main__":
    import_movies(Path(__file__).parent / "data")
