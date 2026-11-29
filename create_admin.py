"""
Create (or reset the password of) a KANTEEN staff account.

Usage:
    python create_admin.py

It asks for a username and a password, then saves the password as a HASH
in the SQLite database. The real password is never stored.

You can also run it without typing, using environment variables:
    STAFF_USERNAME=canteen STAFF_PASSWORD='a-long-password' python create_admin.py
"""

import getpass
import os
import sys

from werkzeug.security import generate_password_hash

from app import SCHEMA, app, connect_db, create_staff_user, init_db

MIN_PASSWORD_LENGTH = 8


def main():
    username = os.environ.get("STAFF_USERNAME") or input("Staff username: ").strip()
    password = os.environ.get("STAFF_PASSWORD") or getpass.getpass("Password (hidden): ")

    if not username:
        print("Username cannot be empty.")
        return 1
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
        return 1

    conn = connect_db(app.config["DATABASE"])
    conn.executescript(SCHEMA)  # make sure the tables exist
    existing = conn.execute(
        "SELECT id FROM staff_users WHERE username = ?", (username,)
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE staff_users SET password_hash = ? WHERE id = ?",
            (generate_password_hash(password), existing["id"]),
        )
        print(f"Password updated for staff user '{username}'.")
    else:
        create_staff_user(conn, username, password)
        print(f"Staff user '{username}' created.")
    init_db(conn)  # also add the sample menu and pickup slots if the database is new
    print(f"Database: {app.config['DATABASE']}")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
