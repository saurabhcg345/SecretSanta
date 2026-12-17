
import hashlib
import hmac
import secrets
import sqlite3

from database.db import get_connection


def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    ).hex()

    return f"{salt}${password_hash}"


def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split("$")

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            600000
        ).hex()

        return hmac.compare_digest(new_hash, original_hash)

    except (ValueError, AttributeError):
        return False


def create_initial_admin():
    with get_connection() as conn:
        existing_admin = conn.execute("""
            SELECT user_id FROM users
            WHERE role_id = (
                SELECT role_id FROM roles
                WHERE role_name = 'Admin'
            )
        """).fetchone()

        if existing_admin:
            print("Admin account already exists.")
            return

        print("\n=== SECRET SANTA ADMIN SETUP ===")

        username = input("Enter admin username: ").strip()
        password = input("Enter admin password: ")
        confirm_password = input("Confirm admin password: ")

        if not username or not password:
            print("Username and password are required.")
            return

        if len(password) < 10:
            print("Password must contain at least 10 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        role = conn.execute("""
            SELECT role_id FROM roles
            WHERE role_name = 'Admin'
        """).fetchone()

        if not role:
            print("Admin role not found. Initialize the database first.")
            return

        try:
            conn.execute("""
                INSERT INTO users (
                    employee_id,
                    username,
                    password_hash,
                    role_id
                )
                VALUES (NULL, ?, ?, ?)
            """, (username, hash_password(password), role["role_id"]))

            print("\nAdmin account created successfully!")

        except sqlite3.IntegrityError:
            print("Username already exists.")


def authenticate_user(username, password):
    with get_connection() as conn:
        user = conn.execute("""
            SELECT
                users.user_id,
                users.username,
                users.password_hash,
                users.is_active,
                roles.role_name
            FROM users
            JOIN roles ON users.role_id = roles.role_id
            WHERE users.username = ?
        """, (username,)).fetchone()

        if not user:
            return None

        if not user["is_active"]:
            return None

        if verify_password(password, user["password_hash"]):
            return {
                "user_id": user["user_id"],
                "username": user["username"],
                "role": user["role_name"]
            }

        return None


if __name__ == "__main__":
    create_initial_admin()
