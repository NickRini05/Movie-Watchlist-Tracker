CREATE TABLE IF NOT EXISTS directors (
    director_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    birth_year SMALLINT UNSIGNED NULL,
    PRIMARY KEY (director_id),
    CONSTRAINT chk_directors_birth_year
        CHECK (birth_year IS NULL OR birth_year >= 1850)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS movies (
    movie_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    title VARCHAR(200) NOT NULL,
    director_id INT UNSIGNED NOT NULL,
    release_year SMALLINT UNSIGNED NULL,
    genre VARCHAR(50) NULL,
    watch_status ENUM('Want to watch', 'Watched') NOT NULL,
    PRIMARY KEY (movie_id),
    INDEX idx_movies_director_id (director_id),
    CONSTRAINT chk_movies_release_year
        CHECK (release_year IS NULL OR release_year >= 1888),
    CONSTRAINT fk_movies_director
        FOREIGN KEY (director_id)
        REFERENCES directors (director_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB
  DEFAULT CHARACTER SET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS reviews (
    review_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    movie_id INT UNSIGNED NOT NULL,
    rating TINYINT UNSIGNED NOT NULL,
    written_review VARCHAR(2000) NULL,
    PRIMARY KEY (review_id),
    UNIQUE KEY uq_reviews_movie_id (movie_id),
    CONSTRAINT chk_reviews_rating
        CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT fk_reviews_movie
        FOREIGN KEY (movie_id)
        REFERENCES movies (movie_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB
  DEFAULT CHARACTER SET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;
