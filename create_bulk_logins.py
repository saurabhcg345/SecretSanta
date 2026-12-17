
import secrets

from database.db import get_connection
from modules.auth.login import hash_password


def create_bulk_logins():
    credentials = []

    with get_connection() as conn:
        role = conn.execute("""
            SELECT role_id
            FROM roles
            WHERE role_name = 'Employee'
        """).fetchone()

        employees = conn.execute("""
            SELECT e.employee_id, e.employee_code, e.full_name
            FROM employees e
            LEFT JOIN users u ON e.employee_id = u.employee_id
            WHERE e.is_active = 1
              AND u.user_id IS NULL
            ORDER BY e.employee_code
        """).fetchall()

        if not employees:
            print("All active employees already have login accounts.")
            return

        for employee in employees:
            username = employee["employee_code"].lower()
            password = secrets.token_urlsafe(10)

            conn.execute("""
                INSERT INTO users (
                    employee_id, username, password_hash, role_id
                )
                VALUES (?, ?, ?, ?)
            """, (
                employee["employee_id"],
                username,
                hash_password(password),
                role["role_id"]
            ))

            credentials.append({
                "employee": employee["full_name"],
                "employee_code": employee["employee_code"],
                "username": username,
                "password": password
            })

    print("\n🎅 EMPLOYEE LOGIN ACCOUNTS CREATED")
    print("=" * 65)

    for account in credentials:
        print(f"\nEmployee: {account['employee']}")
        print(f"Employee ID: {account['employee_code']}")
        print(f"Username: {account['username']}")
        print(f"Temporary Password: {account['password']}")
        print("-" * 40)

    print(f"\nTotal accounts created: {len(credentials)}")


if __name__ == "__main__":
    create_bulk_logins()
