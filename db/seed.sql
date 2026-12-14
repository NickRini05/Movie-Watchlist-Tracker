START TRANSACTION;

INSERT INTO directors (director_id, name, birth_year) VALUES
    (1, 'Greta Gerwig', 1983),
    (2, 'Christopher Nolan', 1970),
    (3, 'Bong Joon Ho', 1969),
    (4, 'Ava DuVernay', 1972),
    (5, 'Martin Scorsese', 1942)
ON DUPLICATE KEY UPDATE
    name = VALUES(name),
    birth_year = VALUES(birth_year);

INSERT INTO movies
    (movie_id, title, director_id, release_year, genre, watch_status)
VALUES
    (1, 'Lady Bird', 1, 2017, 'Comedy-drama', 'Watched'),
    (2, 'Little Women', 1, 2019, 'Drama', 'Watched'),
    (3, 'Inception', 2, 2010, 'Science fiction', 'Watched'),
    (4, 'Oppenheimer', 2, 2023, 'Drama', 'Watched'),
    (5, 'Parasite', 3, 2019, 'Thriller', 'Watched'),
    (6, 'Memories of Murder', 3, 2003, 'Crime', 'Want to watch'),
    (7, 'Selma', 4, 2014, 'Historical drama', 'Want to watch'),
    (8, '13th', 4, 2016, 'Documentary', 'Want to watch'),
    (9, 'Goodfellas', 5, 1990, 'Crime', 'Want to watch'),
    (10, 'The Irishman', 5, 2019, 'Crime', 'Want to watch')
ON DUPLICATE KEY UPDATE
    title = VALUES(title),
    director_id = VALUES(director_id),
    release_year = VALUES(release_year),
    genre = VALUES(genre),
    watch_status = VALUES(watch_status);

INSERT INTO reviews (review_id, movie_id, rating, written_review) VALUES
    (1, 1, 4, 'A thoughtful coming-of-age story.'),
    (2, 2, 5, 'A warm and memorable adaptation.'),
    (3, 3, 5, 'Inventive and rewarding on a second viewing.'),
    (4, 4, 4, 'A compelling historical drama.'),
    (5, 5, 5, 'A sharp, tense story with striking contrasts.')
ON DUPLICATE KEY UPDATE
    movie_id = VALUES(movie_id),
    rating = VALUES(rating),
    written_review = VALUES(written_review);

COMMIT;
