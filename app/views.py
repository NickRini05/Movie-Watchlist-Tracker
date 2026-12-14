# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

from datetime import date

import pymysql
from flask import abort, redirect, render_template, request, url_for

# App modules
from app import app
from app.database import get_db_connection

WATCH_STATUSES = ("Want to watch", "Watched")


def _validate_director_form(form):
    name = form.get("name", "").strip()
    birth_year_text = form.get("birth_year", "").strip()
    form_data = {
        "name": form.get("name", ""),
        "birth_year": birth_year_text,
    }
    errors = {}
    birth_year = None

    if not name:
        errors["name"] = "Name is required."
    elif len(name) > 100:
        errors["name"] = "Name must be 100 characters or fewer."

    if birth_year_text:
        if not birth_year_text.isdecimal():
            errors["birth_year"] = "Birth year must be a whole number."
        else:
            birth_year = int(birth_year_text)
            current_year = date.today().year
            if birth_year < 1850 or birth_year > current_year:
                errors["birth_year"] = (
                    f"Birth year must be between 1850 and {current_year}."
                )

    return {
        "name": name,
        "birth_year": birth_year,
    }, form_data, errors


def _load_director(cursor, director_id):
    cursor.execute(
        """
        SELECT director_id, name, birth_year
        FROM directors
        WHERE director_id = %s
        """,
        (director_id,),
    )
    director = cursor.fetchone()
    if director is None:
        return None, []

    cursor.execute(
        """
        SELECT movie_id, title, release_year, watch_status
        FROM movies
        WHERE director_id = %s
        ORDER BY title, release_year
        """,
        (director_id,),
    )
    return director, cursor.fetchall()


def _validate_movie_form(form):
    title = form.get("title", "").strip()
    director_id_text = form.get("director_id", "").strip()
    release_year_text = form.get("release_year", "").strip()
    genre = form.get("genre", "").strip()
    watch_status = form.get("watch_status", "").strip()
    form_data = {
        "title": form.get("title", ""),
        "director_id": director_id_text,
        "release_year": release_year_text,
        "genre": form.get("genre", ""),
        "watch_status": watch_status,
    }
    errors = {}
    director_id = None
    release_year = None

    if not title:
        errors["title"] = "Title is required."
    elif len(title) > 200:
        errors["title"] = "Title must be 200 characters or fewer."

    if not director_id_text.isdecimal() or int(director_id_text) < 1:
        errors["director_id"] = "Select a director."
    else:
        director_id = int(director_id_text)

    if release_year_text:
        if not release_year_text.isdecimal():
            errors["release_year"] = "Release year must be a whole number."
        else:
            release_year = int(release_year_text)
            if not 1888 <= release_year <= 65535:
                errors["release_year"] = (
                    "Release year must be between 1888 and 65535."
                )

    if len(genre) > 50:
        errors["genre"] = "Genre must be 50 characters or fewer."

    if watch_status not in WATCH_STATUSES:
        errors["watch_status"] = "Select a valid watch status."

    return {
        "title": title,
        "director_id": director_id,
        "release_year": release_year,
        "genre": genre or None,
        "watch_status": watch_status,
    }, form_data, errors


def _load_directors(cursor):
    cursor.execute(
        """
        SELECT director_id, name, birth_year
        FROM directors
        ORDER BY name, birth_year, director_id
        """
    )
    return cursor.fetchall()


def _load_movie(cursor, movie_id):
    cursor.execute(
        """
        SELECT movies.movie_id,
               movies.title,
               movies.director_id,
               directors.name AS director_name,
               movies.release_year,
               movies.genre,
               movies.watch_status
        FROM movies
        INNER JOIN directors
            ON directors.director_id = movies.director_id
        WHERE movies.movie_id = %s
        """,
        (movie_id,),
    )
    movie = cursor.fetchone()
    if movie is None:
        return None, False

    cursor.execute(
        "SELECT review_id FROM reviews WHERE movie_id = %s",
        (movie_id,),
    )
    return movie, cursor.fetchone() is not None


def _find_movie_title_conflict(cursor, title, release_year, current_movie_id=None):
    query = """
        SELECT movie_id, release_year
        FROM movies
        WHERE title = %s
    """
    parameters = [title]
    if current_movie_id is not None:
        query += " AND movie_id <> %s"
        parameters.append(current_movie_id)
    cursor.execute(query, tuple(parameters))
    for existing_movie in cursor.fetchall():
        existing_year = existing_movie["release_year"]
        if (
            release_year is None
            or existing_year is None
            or release_year == existing_year
        ):
            return existing_movie
    return None


def _movie_title_error(conflict, release_year):
    if release_year is None or conflict["release_year"] is None:
        return (
            "A release year is missing for one of these movies. "
            "Enter the missing year before saving another movie with this title."
        )
    return (
        "A movie with this title and release year already exists. "
        "Choose a different release year."
    )


def _render_movie_form(movie, directors, form_data, errors):
    return render_template(
        "movies/form.html",
        movie=movie,
        directors=directors,
        form_data=form_data,
        errors=errors,
        watch_statuses=WATCH_STATUSES,
    )


def _validate_review_form(form):
    movie_id_text = form.get("movie_id", "").strip()
    rating_text = form.get("rating", "").strip()
    written_review = form.get("written_review", "")
    form_data = {
        "movie_id": movie_id_text,
        "rating": rating_text,
        "written_review": written_review,
    }
    errors = {}
    movie_id = None
    rating = None

    if not movie_id_text.isdecimal() or int(movie_id_text) < 1:
        errors["movie_id"] = "Select a movie."
    else:
        movie_id = int(movie_id_text)

    if not rating_text.isdecimal():
        errors["rating"] = "Rating must be a whole number from 1 through 5."
    else:
        rating = int(rating_text)
        if rating < 1 or rating > 5:
            errors["rating"] = "Rating must be a whole number from 1 through 5."

    if len(written_review) > 2000:
        errors["written_review"] = "Review text must be 2000 characters or fewer."

    return {
        "movie_id": movie_id,
        "rating": rating,
        "written_review": written_review or None,
    }, form_data, errors


def _load_review_movies(cursor, review_id=None):
    review_join = "reviews.movie_id = movies.movie_id"
    parameters = ()
    if review_id is not None:
        review_join += " AND reviews.review_id <> %s"
        parameters = (review_id,)

    cursor.execute(
        f"""
        SELECT movies.movie_id,
               movies.title,
               movies.release_year,
               movies.watch_status,
               CASE WHEN reviews.review_id IS NULL THEN 0 ELSE 1 END AS has_review
        FROM movies
        LEFT JOIN reviews ON {review_join}
        ORDER BY movies.title, movies.release_year, movies.movie_id
        """,
        parameters,
    )
    return cursor.fetchall()


def _load_review(cursor, review_id):
    cursor.execute(
        """
        SELECT reviews.review_id,
               reviews.movie_id,
               reviews.rating,
               reviews.written_review,
               movies.title,
               movies.release_year,
               movies.watch_status
        FROM reviews
        INNER JOIN movies ON movies.movie_id = reviews.movie_id
        WHERE reviews.review_id = %s
        """,
        (review_id,),
    )
    return cursor.fetchone()


def _load_review_target(cursor, movie_id, review_id=None):
    cursor.execute(
        """
        SELECT movie_id, watch_status
        FROM movies
        WHERE movie_id = %s
        """,
        (movie_id,),
    )
    movie = cursor.fetchone()
    if movie is None:
        return "Select an existing movie."
    if movie["watch_status"] != "Watched":
        return "Mark the movie as Watched before adding a review."

    query = "SELECT review_id FROM reviews WHERE movie_id = %s"
    parameters = [movie_id]
    if review_id is not None:
        query += " AND review_id <> %s"
        parameters.append(review_id)
    cursor.execute(query, tuple(parameters))
    if cursor.fetchone() is not None:
        return "This movie already has a review."
    return None


def _render_review_form(review, movies, form_data, errors):
    return render_template(
        "reviews/form.html",
        review=review,
        movies=movies,
        form_data=form_data,
        errors=errors,
    )


@app.route("/directors")
def director_list():
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT directors.director_id,
                       directors.name,
                       directors.birth_year,
                       COUNT(movies.movie_id) AS movie_count
                FROM directors
                LEFT JOIN movies
                    ON movies.director_id = directors.director_id
                GROUP BY directors.director_id,
                         directors.name,
                         directors.birth_year
                ORDER BY directors.name, directors.birth_year, directors.director_id
                """
            )
            directors = cursor.fetchall()
    finally:
        connection.close()

    return render_template("directors/list.html", directors=directors)


@app.route("/directors/new", methods=["GET", "POST"])
def director_create():
    if request.method == "GET":
        return render_template(
            "directors/form.html",
            director=None,
            form_data={"name": "", "birth_year": ""},
            errors={},
            current_year=date.today().year,
        )

    director_data, form_data, errors = _validate_director_form(request.form)
    if errors:
        return (
            render_template(
                "directors/form.html",
                director=None,
                form_data=form_data,
                errors=errors,
                current_year=date.today().year,
            ),
            200,
        )

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO directors (name, birth_year)
                VALUES (%s, %s)
                """,
                (director_data["name"], director_data["birth_year"]),
            )
            director_id = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()

    return redirect(url_for("director_detail", director_id=director_id))


@app.route("/directors/<int:director_id>")
def director_detail(director_id):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            director, movies = _load_director(cursor, director_id)
    finally:
        connection.close()

    if director is None:
        abort(404)
    return render_template(
        "directors/detail.html",
        director=director,
        movies=movies,
    )


@app.route("/directors/<int:director_id>/edit", methods=["GET", "POST"])
def director_edit(director_id):
    if request.method == "POST":
        director_data, form_data, errors = _validate_director_form(request.form)
        if errors:
            return (
                render_template(
                    "directors/form.html",
                    director={"director_id": director_id},
                    form_data=form_data,
                    errors=errors,
                    current_year=date.today().year,
                ),
                200,
            )
    else:
        director_data = None
        errors = {}

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT director_id, name, birth_year
                FROM directors
                WHERE director_id = %s
                """,
                (director_id,),
            )
            director = cursor.fetchone()
            if director is None:
                abort(404)

            if request.method == "POST":
                cursor.execute(
                    """
                    UPDATE directors
                    SET name = %s, birth_year = %s
                    WHERE director_id = %s
                    """,
                    (
                        director_data["name"],
                        director_data["birth_year"],
                        director_id,
                    ),
                )
        if request.method == "POST":
            connection.commit()
    finally:
        connection.close()

    if request.method == "POST":
        return redirect(url_for("director_detail", director_id=director_id))

    return render_template(
        "directors/form.html",
        director=director,
        form_data={
            "name": director["name"],
            "birth_year": director["birth_year"] or "",
        },
        errors=errors,
        current_year=date.today().year,
    )


@app.route("/directors/<int:director_id>/delete", methods=["POST"])
def director_delete(director_id):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            director, movies = _load_director(cursor, director_id)
            if director is None:
                abort(404)

            if movies:
                return render_template(
                    "directors/detail.html",
                    director=director,
                    movies=movies,
                    error_message=(
                        "Cannot delete this director while movies are linked. "
                        "Remove or reassign the movies first."
                    ),
                )

            cursor.execute(
                "DELETE FROM directors WHERE director_id = %s",
                (director_id,),
            )
            if cursor.rowcount != 1:
                abort(404)
        connection.commit()
    except pymysql.err.IntegrityError as error:
        connection.rollback()
        if not error.args or error.args[0] != 1451:
            raise

        with connection.cursor() as cursor:
            director, movies = _load_director(cursor, director_id)
        if director is None:
            abort(404)
        return render_template(
            "directors/detail.html",
            director=director,
            movies=movies,
            error_message=(
                "Cannot delete this director while movies are linked. "
                "Remove or reassign the movies first."
            ),
        )
    finally:
        connection.close()

    return redirect(url_for("director_list"))


@app.route("/movies")
def movie_list():
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT movies.movie_id,
                       movies.title,
                       movies.release_year,
                       movies.genre,
                       movies.watch_status,
                       directors.name AS director_name
                FROM movies
                INNER JOIN directors
                    ON directors.director_id = movies.director_id
                ORDER BY movies.title, movies.release_year, movies.movie_id
                """
            )
            movies = cursor.fetchall()
    finally:
        connection.close()

    return render_template("movies/list.html", movies=movies)


@app.route("/movies/new", methods=["GET", "POST"])
def movie_create():
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            directors = _load_directors(cursor)
            if request.method == "GET":
                return _render_movie_form(
                    movie=None,
                    directors=directors,
                    form_data={
                        "title": "",
                        "director_id": "",
                        "release_year": "",
                        "genre": "",
                        "watch_status": "",
                    },
                    errors={},
                )

            movie_data, form_data, errors = _validate_movie_form(request.form)
            director_ids = {director["director_id"] for director in directors}
            if (
                movie_data["director_id"] is not None
                and movie_data["director_id"] not in director_ids
            ):
                errors["director_id"] = "Select an existing director."

            if not errors:
                conflict = _find_movie_title_conflict(
                    cursor,
                    movie_data["title"],
                    movie_data["release_year"],
                )
                if conflict is not None:
                    errors["title"] = _movie_title_error(
                        conflict,
                        movie_data["release_year"],
                    )

            if errors:
                return _render_movie_form(
                    movie=None,
                    directors=directors,
                    form_data=form_data,
                    errors=errors,
                )

            cursor.execute(
                """
                INSERT INTO movies
                    (title, director_id, release_year, genre, watch_status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    movie_data["title"],
                    movie_data["director_id"],
                    movie_data["release_year"],
                    movie_data["genre"],
                    movie_data["watch_status"],
                ),
            )
            movie_id = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()

    return redirect(url_for("movie_detail", movie_id=movie_id))


@app.route("/movies/<int:movie_id>")
def movie_detail(movie_id):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            movie, has_review = _load_movie(cursor, movie_id)
    finally:
        connection.close()

    if movie is None:
        abort(404)
    return render_template(
        "movies/detail.html",
        movie=movie,
        has_review=has_review,
    )


@app.route("/movies/<int:movie_id>/edit", methods=["GET", "POST"])
def movie_edit(movie_id):
    movie_data = None
    errors = {}
    form_data = None
    if request.method == "POST":
        movie_data, form_data, errors = _validate_movie_form(request.form)

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            movie, has_review = _load_movie(cursor, movie_id)
            if movie is None:
                abort(404)
            directors = _load_directors(cursor)

            if request.method == "POST":
                director_ids = {director["director_id"] for director in directors}
                if (
                    movie_data["director_id"] is not None
                    and movie_data["director_id"] not in director_ids
                ):
                    errors["director_id"] = "Select an existing director."

                if (
                    not errors
                    and has_review
                    and movie_data["watch_status"] == "Want to watch"
                ):
                    errors["watch_status"] = (
                        "Delete the linked review before changing this movie "
                        "to Want to watch."
                    )

                if not errors:
                    conflict = _find_movie_title_conflict(
                        cursor,
                        movie_data["title"],
                        movie_data["release_year"],
                        current_movie_id=movie_id,
                    )
                    if conflict is not None:
                        errors["title"] = _movie_title_error(
                            conflict,
                            movie_data["release_year"],
                        )

                if errors:
                    return _render_movie_form(
                        movie=movie,
                        directors=directors,
                        form_data=form_data,
                        errors=errors,
                    )

                cursor.execute(
                    """
                    UPDATE movies
                    SET title = %s,
                        director_id = %s,
                        release_year = %s,
                        genre = %s,
                        watch_status = %s
                    WHERE movie_id = %s
                    """,
                    (
                        movie_data["title"],
                        movie_data["director_id"],
                        movie_data["release_year"],
                        movie_data["genre"],
                        movie_data["watch_status"],
                        movie_id,
                    ),
                )
        if request.method == "POST":
            connection.commit()
    finally:
        connection.close()

    if request.method == "POST":
        return redirect(url_for("movie_detail", movie_id=movie_id))

    return _render_movie_form(
        movie=movie,
        directors=directors,
        form_data={
            "title": movie["title"],
            "director_id": movie["director_id"],
            "release_year": movie["release_year"] or "",
            "genre": movie["genre"] or "",
            "watch_status": movie["watch_status"],
        },
        errors=errors,
    )


@app.route("/movies/<int:movie_id>/delete", methods=["POST"])
def movie_delete(movie_id):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            movie, has_review = _load_movie(cursor, movie_id)
            if movie is None:
                abort(404)

            if has_review:
                return render_template(
                    "movies/detail.html",
                    movie=movie,
                    has_review=True,
                    error_message=(
                        "Delete the linked review before deleting this movie."
                    ),
                )

            cursor.execute(
                "DELETE FROM movies WHERE movie_id = %s",
                (movie_id,),
            )
            if cursor.rowcount != 1:
                abort(404)
        connection.commit()
    except pymysql.err.IntegrityError as error:
        connection.rollback()
        if not error.args or error.args[0] != 1451:
            raise

        with connection.cursor() as cursor:
            movie, has_review = _load_movie(cursor, movie_id)
        if movie is None:
            abort(404)
        return render_template(
            "movies/detail.html",
            movie=movie,
            has_review=has_review,
            error_message="Delete the linked review before deleting this movie.",
        )
    finally:
        connection.close()

    return redirect(url_for("movie_list"))


@app.route("/reviews")
def review_list():
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT reviews.review_id,
                       reviews.rating,
                       reviews.written_review,
                       movies.movie_id,
                       movies.title,
                       movies.release_year,
                       movies.watch_status
                FROM reviews
                INNER JOIN movies ON movies.movie_id = reviews.movie_id
                ORDER BY movies.title, movies.release_year
                """
            )
            reviews = cursor.fetchall()
    finally:
        connection.close()

    return render_template("reviews/list.html", reviews=reviews)


@app.route("/reviews/new", methods=["GET", "POST"])
def review_create():
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            movies = _load_review_movies(cursor)
            if request.method == "GET":
                return _render_review_form(
                    review=None,
                    movies=movies,
                    form_data={
                        "movie_id": "",
                        "rating": "",
                        "written_review": "",
                    },
                    errors={},
                )

            review_data, form_data, errors = _validate_review_form(request.form)
            if not errors:
                target_error = _load_review_target(
                    cursor,
                    review_data["movie_id"],
                )
                if target_error:
                    errors["movie_id"] = target_error

            if errors:
                return _render_review_form(
                    review=None,
                    movies=movies,
                    form_data=form_data,
                    errors=errors,
                )

            try:
                cursor.execute(
                    """
                    INSERT INTO reviews (movie_id, rating, written_review)
                    VALUES (%s, %s, %s)
                    """,
                    (
                        review_data["movie_id"],
                        review_data["rating"],
                        review_data["written_review"],
                    ),
                )
                review_id = cursor.lastrowid
                connection.commit()
            except pymysql.err.IntegrityError as error:
                connection.rollback()
                if not error.args or error.args[0] != 1062:
                    raise
                errors["movie_id"] = "This movie already has a review."
                return _render_review_form(
                    review=None,
                    movies=movies,
                    form_data=form_data,
                    errors=errors,
                )
    finally:
        connection.close()

    return redirect(url_for("review_detail", review_id=review_id))


@app.route("/reviews/<int:review_id>")
def review_detail(review_id):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            review = _load_review(cursor, review_id)
    finally:
        connection.close()

    if review is None:
        abort(404)
    return render_template("reviews/detail.html", review=review)


@app.route("/reviews/<int:review_id>/edit", methods=["GET", "POST"])
def review_edit(review_id):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            review = _load_review(cursor, review_id)
            if review is None:
                abort(404)
            movies = _load_review_movies(cursor, review_id=review_id)

            if request.method == "GET":
                return _render_review_form(
                    review=review,
                    movies=movies,
                    form_data={
                        "movie_id": review["movie_id"],
                        "rating": review["rating"],
                        "written_review": review["written_review"] or "",
                    },
                    errors={},
                )

            review_data, form_data, errors = _validate_review_form(request.form)
            if not errors:
                target_error = _load_review_target(
                    cursor,
                    review_data["movie_id"],
                    review_id=review_id,
                )
                if target_error:
                    errors["movie_id"] = target_error

            if errors:
                return _render_review_form(
                    review=review,
                    movies=movies,
                    form_data=form_data,
                    errors=errors,
                )

            try:
                cursor.execute(
                    """
                    UPDATE reviews
                    SET movie_id = %s,
                        rating = %s,
                        written_review = %s
                    WHERE review_id = %s
                    """,
                    (
                        review_data["movie_id"],
                        review_data["rating"],
                        review_data["written_review"],
                        review_id,
                    ),
                )
                connection.commit()
            except pymysql.err.IntegrityError as error:
                connection.rollback()
                if not error.args or error.args[0] != 1062:
                    raise
                errors["movie_id"] = "This movie already has a review."
                return _render_review_form(
                    review=review,
                    movies=movies,
                    form_data=form_data,
                    errors=errors,
                )
    finally:
        connection.close()

    return redirect(url_for("review_detail", review_id=review_id))


@app.route("/reviews/<int:review_id>/delete", methods=["POST"])
def review_delete(review_id):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            review = _load_review(cursor, review_id)
            if review is None:
                abort(404)
            cursor.execute(
                "DELETE FROM reviews WHERE review_id = %s",
                (review_id,),
            )
            if cursor.rowcount != 1:
                abort(404)
        connection.commit()
    finally:
        connection.close()

    return redirect(url_for("review_list"))


# App main route + generic routing
@app.route('/')
def index():
    search_term = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "").strip()
    if selected_status and selected_status not in WATCH_STATUSES:
        abort(
            400,
            description="Watch status must be Want to watch or Watched.",
        )

    conditions = []
    parameters = []
    if search_term:
        conditions.append("movies.title LIKE %s ESCAPE '!'")
        escaped_search_term = (
            search_term.replace("!", "!!")
            .replace("%", "!%")
            .replace("_", "!_")
        )
        parameters.append(f"%{escaped_search_term}%")
    if selected_status:
        conditions.append("movies.watch_status = %s")
        parameters.append(selected_status)

    query = """
        SELECT movies.movie_id,
               movies.title,
               directors.name AS director_name,
               movies.release_year,
               movies.genre,
               movies.watch_status
        FROM movies
        INNER JOIN directors
            ON movies.director_id = directors.director_id
    """
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY movies.title, movies.release_year, movies.movie_id"

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, tuple(parameters))
            movies = cursor.fetchall()
    finally:
        connection.close()

    return render_template(
        'index.html',
        movies=movies,
        search_term=search_term,
        selected_status=selected_status,
        watch_statuses=WATCH_STATUSES,
    )


@app.route('/about')
def about():
    return render_template('about.html')
