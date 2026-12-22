
import os
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

from db import get_connection
from tmdb import search_movie

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "development-key-change-me")


# ==========================================
# DATABASE FUNCTIONS
# ==========================================

def query_db(sql, values=(), one=False):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(sql, values)
        return cursor.fetchone() if one else cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def execute_db(sql, values=()):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(sql, values)
        connection.commit()
        return cursor.lastrowid
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


# ==========================================
# TMDB INTEGRATION
# ==========================================

def update_movie_from_tmdb(movie):
    if movie.get("poster_path") and movie.get("tmdb_id"):
        return movie

    try:
        print("Fetching from TMDB:", movie["title"])

        tmdb_data = search_movie(
            movie["title"],
            movie.get("release_year")
        )

        if not tmdb_data:
            print("TMDB: No matching movie found.")
            return movie

        execute_db(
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
                tmdb_data.get("poster_path"),
                tmdb_data.get("overview"),
                tmdb_data.get("release_date") or None,
                tmdb_data.get("backdrop_path"),
                movie["movie_id"]
            )
        )

        print("TMDB information saved:", movie["title"])

        updated_movie = query_db(
            "SELECT * FROM movies WHERE movie_id = %s",
            (movie["movie_id"],),
            one=True
        )

        return updated_movie if updated_movie else movie

    except Exception as error:
        print("TMDB ERROR:", repr(error))
        return movie


# ==========================================
# LOGIN PROTECTION
# ==========================================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to use your watchlist.", "warning")
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Please sign in as the administrator.", "warning")
            return redirect(url_for("admin_login"))
        return function(*args, **kwargs)
    return wrapper


# ==========================================
# HOME
# ==========================================

@app.route("/")
def home():
    featured = query_db(
        """
        SELECT * FROM movies
        ORDER BY average_rating DESC, title
        LIMIT 8
        """
    )

    total = query_db(
        "SELECT COUNT(*) AS total FROM movies",
        one=True
    )["total"]

    return render_template("index.html", featured=featured, total=total)


# ==========================================
# EXPLORE
# ==========================================

@app.route("/explore")
def explore():
    search = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()

    sql = "SELECT * FROM movies WHERE 1=1"
    values = []

    if search:
        sql += " AND title LIKE %s"
        values.append(f"%{search}%")

    if genre:
        sql += " AND genres LIKE %s"
        values.append(f"%{genre}%")

    sql += " ORDER BY title LIMIT 300"

    movies = query_db(sql, tuple(values))

    genres = [
        "Action", "Adventure", "Animation", "Comedy", "Crime",
        "Documentary", "Drama", "Fantasy", "Horror", "Mystery",
        "Romance", "Science Fiction", "Thriller"
    ]

    return render_template(
        "explore.html",
        movies=movies,
        genres=genres,
        search=search,
        selected_genre=genre
    )


# ==========================================
# MOVIE DETAILS
# ==========================================

@app.route("/movie/<int:movie_id>")
def movie_detail(movie_id):
    print("MOVIE DETAIL ROUTE WORKING:", movie_id)

    movie = query_db(
        "SELECT * FROM movies WHERE movie_id = %s",
        (movie_id,),
        one=True
    )

    if not movie:
        flash("That movie could not be found.", "warning")
        return redirect(url_for("explore"))

    movie = update_movie_from_tmdb(movie)

    return render_template("movie.html", movie=movie)


# ==========================================
# REGISTER
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3 or len(password) < 8:
            flash("Username must have 3 characters and password 8 characters.", "warning")
            return redirect(url_for("register"))

        try:
            execute_db(
                """
                INSERT INTO users (username, password_hash)
                VALUES (%s, %s)
                """,
                (username, generate_password_hash(password))
            )

            flash("Account created. You can now log in.", "success")
            return redirect(url_for("login"))

        except Exception as error:
            print("Registration error:", repr(error))
            flash("That username may already exist.", "warning")

    return render_template("auth.html", mode="Register")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = query_db(
            "SELECT * FROM users WHERE username = %s",
            (username,),
            one=True
        )

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["user_id"]
            session["username"] = user["username"]

            flash("Welcome back!", "success")
            return redirect(url_for("watchlist"))

        flash("Incorrect username or password.", "warning")

    return render_template("auth.html", mode="Login")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


# ==========================================
# WATCHLIST
# ==========================================

@app.route("/watchlist")
@login_required
def watchlist():
    movies = query_db(
        """
        SELECT m.*, w.watched, w.watchlist_id
        FROM watchlist w
        JOIN movies m ON w.movie_id = m.movie_id
        WHERE w.user_id = %s
        ORDER BY w.created_at DESC
        """,
        (session["user_id"],)
    )

    return render_template("watchlist.html", movies=movies)


@app.route("/watchlist/add/<int:movie_id>", methods=["POST"])
@login_required
def add_watchlist(movie_id):
    execute_db(
        """
        INSERT IGNORE INTO watchlist (user_id, movie_id)
        VALUES (%s, %s)
        """,
        (session["user_id"], movie_id)
    )

    flash("Movie saved to your watchlist.", "success")
    return redirect(request.referrer or url_for("explore"))


@app.route("/watchlist/toggle/<int:watchlist_id>", methods=["POST"])
@login_required
def toggle_watched(watchlist_id):
    item = query_db(
        """
        SELECT watched FROM watchlist
        WHERE watchlist_id = %s AND user_id = %s
        """,
        (watchlist_id, session["user_id"]),
        one=True
    )

    if item:
        execute_db(
            """
            UPDATE watchlist SET watched = %s
            WHERE watchlist_id = %s AND user_id = %s
            """,
            (not item["watched"], watchlist_id, session["user_id"])
        )

    return redirect(url_for("watchlist"))


@app.route("/watchlist/remove/<int:watchlist_id>", methods=["POST"])
@login_required
def remove_watchlist(watchlist_id):
    execute_db(
        """
        DELETE FROM watchlist
        WHERE watchlist_id = %s AND user_id = %s
        """,
        (watchlist_id, session["user_id"])
    )

    flash("Movie removed.", "success")
    return redirect(url_for("watchlist"))


# ==========================================
# ADMIN
# ==========================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")

        if password and password == os.getenv("ADMIN_PASSWORD", ""):
            session["is_admin"] = True
            return redirect(url_for("admin"))

        flash("Incorrect administrator password.", "warning")

    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("home"))


@app.route("/admin")
@admin_required
def admin():
    movies = query_db(
        "SELECT * FROM movies ORDER BY title LIMIT 300"
    )

    total = query_db(
        "SELECT COUNT(*) AS total FROM movies",
        one=True
    )["total"]

    return render_template("admin.html", movies=movies, total=total)


@app.route("/admin/add", methods=["POST"])
@admin_required
def admin_add():
    title = request.form.get("title", "").strip()
    genres = request.form.get("genres", "").strip()
    year = request.form.get("year") or None

    if title:
        execute_db(
            """
            INSERT INTO movies (title, genres, release_year)
            VALUES (%s, %s, %s)
            """,
            (title, genres, year)
        )
        flash("Movie added.", "success")

    return redirect(url_for("admin"))


@app.route("/admin/delete/<int:movie_id>", methods=["POST"])
@admin_required
def admin_delete(movie_id):
    execute_db(
        "DELETE FROM movies WHERE movie_id = %s",
        (movie_id,)
    )

    flash("Movie deleted.", "success")
    return redirect(url_for("admin"))


# ==========================================
# ERROR HANDLER
# ==========================================

@app.errorhandler(500)
def server_error(error):
    return render_template("error.html"), 500


# ==========================================
# RUN
# ==========================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )
