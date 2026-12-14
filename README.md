# Movie Watchlist Tracker

A personal movie watchlist built with Flask and MySQL. Track movies you want to watch, mark them as watched, and save a rating and review for each watched movie.

- Manage movies, directors, and reviews.
- Search by title and filter by watch status.
- Keep reviews consistent with watch status. Each watched movie can have one review, and it must be removed before the movie can be moved back to the watchlist.

## Run locally

Install Python and MySQL. Create a database named `movie_watchlist`, select it, and run [db/schema.sql](db/schema.sql). To start with sample records, run [db/seed.sql](db/seed.sql) next.

From the project folder, set the database connection values for your MySQL account. For PowerShell:

```powershell
$env:MYSQL_HOST = "127.0.0.1"
$env:MYSQL_PORT = "3306"
$env:MYSQL_USER = "your-mysql-user"
$env:MYSQL_PASSWORD = "your-local-password"
$env:MYSQL_DATABASE = "movie_watchlist"
python -m pip install -r requirements.txt
python -m flask --app run run
```

Open http://127.0.0.1:5000/. The app is designed for local, single-user use.
