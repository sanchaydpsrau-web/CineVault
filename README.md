# CineVault

A Class 12 Computer Science project: a movie discovery and personal watchlist web application using Python, Flask and MySQL.

## Requirements
- Python 3.10+
- MySQL Server
- MySQL Workbench (recommended)
- VS Code (recommended)

## Setup on Windows
1. Install Python and MySQL Server. During Python installation, enable **Add Python to PATH**.
2. Open this folder in VS Code.
3. Open Terminal > New Terminal.
4. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use Command Prompt terminal and run:
   `\.venv\Scripts\activate.bat`

5. Install libraries:

   ```powershell
   python -m pip install -r requirements.txt
   ```

6. Copy `.env.example` to `.env`. Enter your own MySQL password and change SECRET_KEY and ADMIN_PASSWORD. Never share `.env`.
7. In MySQL Workbench, open `schema.sql` and execute it.
8. Download the **MovieLens small** dataset from https://grouplens.org/datasets/movielens/latest/
9. Extract it and copy `movies.csv` and (optionally) `ratings.csv` into this project's `data` folder.
10. Import records:

    ```powershell
    python import_movies.py
    ```

11. Start the website:

    ```powershell
    python app.py
    ```

12. Open http://127.0.0.1:5000 in your browser.

## Admin
Open http://127.0.0.1:5000/admin/login and enter the ADMIN_PASSWORD from your private `.env` file. This is a simple school-project admin gate, not a production-grade admin identity system.

## Features
- Movie catalogue loaded from MySQL
- Search by title and filter by genre
- Movie detail page
- User registration and login with hashed passwords
- Personal watchlist and watched status
- Basic admin add/delete functions

## Notes
- The MovieLens dataset supplies movie titles and genres. Average ratings are calculated from `ratings.csv` if you include it.
- Poster artwork is a designed placeholder, not an official movie poster. Rich posters/overviews can be added later using a licensed movie metadata API and its attribution rules.
- The app uses parameterized SQL queries for user-supplied values.
- This is an educational prototype. Before public deployment, add CSRF protection, stronger admin authentication, secure production settings and more validation.
