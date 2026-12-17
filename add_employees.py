
from database.db import get_connection


def add_employee():
    print("\n🎅 SECRET SANTA - EMPLOYEE REGISTRATION")
    print("-" * 40)

    while True:
        employee_code = input("Employee ID: ").strip().upper()
        if not employee_code:
            print("Employee ID is required.")
            continue
        break

    full_name = input("Full Name: ").strip()
    gender = input("Gender (Male/Female/Other): ").strip()
    department = input("Department: ").strip()
    email = input("Email (optional): ").strip() or None

    if not full_name:
        print("Full name is required.")
        return

    try:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO employees (
                    employee_code, full_name, gender, department, email
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                employee_code,
                full_name,
                gender,
                department,
                email
            ))

        print(f"\n✅ {full_name} added successfully!")

    except Exception as error:
        print(f"\n❌ Could not add employee: {error}")


def main():
    while True:
        add_employee()

        another = input("\nAdd another employee? (y/n): ").strip().lower()

        if another != "y":
            break

    print("\nEmployee registration completed!")

    reset = input(
        "\nReset existing 2026 Secret Santa assignments? "
        "Type RESET to confirm: "
    ).strip()

    if reset == "RESET":
        with get_connection() as conn:
            event = conn.execute("""
                SELECT event_id
                FROM events
                WHERE event_year = 2026
                ORDER BY event_id DESC
                LIMIT 1
            """).fetchone()

            if event:
                conn.execute("""
                    DELETE FROM assignments
                    WHERE event_id = ?
                """, (event["event_id"],))

                conn.execute("""
                    UPDATE events
                    SET status = 'Draft'
                    WHERE event_id = ?
                """, (event["event_id"],))

                print("\n✅ Existing assignments reset.")
                print("You can generate fresh assignments after creating logins.")
            else:
                print("\nNo 2026 event found.")
    else:
        print("\nExisting assignments have been kept unchanged.")


if __name__ == "__main__":
    main()
