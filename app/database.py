import pymysql
from flask import current_app


def get_db_connection():
    required_settings = ("MYSQL_USER", "MYSQL_DATABASE")
    missing_settings = [
        setting
        for setting in required_settings
        if not current_app.config.get(setting)
    ]
    if missing_settings:
        missing = ", ".join(missing_settings)
        raise RuntimeError(
            f"Missing MySQL configuration: {missing}. "
            "Set the corresponding environment variables before starting the app."
        )

    return pymysql.connect(
        host=current_app.config["MYSQL_HOST"],
        port=current_app.config["MYSQL_PORT"],
        user=current_app.config["MYSQL_USER"],
        password=current_app.config["MYSQL_PASSWORD"],
        database=current_app.config["MYSQL_DATABASE"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
    )
