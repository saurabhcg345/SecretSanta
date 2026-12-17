
import sqlite3
import streamlit as st

from database.db import get_connection
from modules.auth.login import hash_password


def render_user_management():
    st.title("Employee Login Management")
    st.caption("Create and manage employee login accounts.")

    with get_connection() as conn:
        employees = conn.execute("""
            SELECT e.employee_id, e.employee_code, e.full_name
            FROM employees e
            LEFT JOIN users u ON e.employee_id = u.employee_id
            WHERE e.is_active = 1 AND u.user_id IS NULL
            ORDER BY e.full_name
        """).fetchall()

        accounts = conn.execute("""
            SELECT u.user_id, u.username, u.is_active,
                   e.employee_code, e.full_name
            FROM users u
            JOIN roles r ON u.role_id = r.role_id
            JOIN employees e ON u.employee_id = e.employee_id
            WHERE r.role_name = 'Employee'
            ORDER BY e.full_name
        """).fetchall()

    tab1, tab2 = st.tabs(["Create Login", "Manage Logins"])

    # CREATE
    with tab1:
        st.subheader("Create Employee Account")

        if not employees:
            st.info("All active employees already have accounts.")
        else:
            employee_options = {
                f"{e['employee_code']} - {e['full_name']}": e["employee_id"]
                for e in employees
            }

            with st.form("create_login_form"):
                selected = st.selectbox(
                    "Select Employee",
                    list(employee_options.keys())
                )
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")

                submitted = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

                if submitted:
                    if not username.strip() or len(password) < 8:
                        st.error("Enter a username and password of at least 8 characters.")
                    else:
                        try:
                            with get_connection() as conn:
                                role = conn.execute(
                                    "SELECT role_id FROM roles WHERE role_name = 'Employee'"
                                ).fetchone()

                                conn.execute("""
                                    INSERT INTO users (
                                        employee_id, username, password_hash, role_id
                                    )
                                    VALUES (?, ?, ?, ?)
                                """, (
                                    employee_options[selected],
                                    username.strip(),
                                    hash_password(password),
                                    role["role_id"]
                                ))

                            st.success("Employee login created!")
                            st.rerun()

                        except sqlite3.IntegrityError:
                            st.error("Username already exists or employee has an account.")

    # READ / UPDATE / DELETE
    with tab2:
        st.subheader("Existing Employee Accounts")

        if not accounts:
            st.info("No employee accounts created yet.")
        else:
            st.dataframe(
                [
                    {
                        "Employee ID": a["employee_code"],
                        "Employee": a["full_name"],
                        "Username": a["username"],
                        "Status": "Active" if a["is_active"] else "Inactive"
                    }
                    for a in accounts
                ],
                use_container_width=True,
                hide_index=True
            )

            account_options = {
                f"{a['employee_code']} - {a['full_name']} ({a['username']})":
                a["user_id"]
                for a in accounts
            }

            selected_account = st.selectbox(
                "Select Account to Manage",
                list(account_options.keys())
            )

            user_id = account_options[selected_account]

            with get_connection() as conn:
                account = conn.execute(
                    "SELECT * FROM users WHERE user_id = ?",
                    (user_id,)
                ).fetchone()

            with st.form("update_account_form"):
                new_username = st.text_input(
                    "Username",
                    value=account["username"]
                )
                new_password = st.text_input(
                    "New Password (leave blank to keep current)",
                    type="password"
                )

                update = st.form_submit_button(
                    "Update Account",
                    use_container_width=True
                )

                if update:
                    if not new_username.strip():
                        st.error("Username is required.")
                    elif new_password and len(new_password) < 8:
                        st.error("Password must have at least 8 characters.")
                    else:
                        try:
                            with get_connection() as conn:
                                if new_password:
                                    conn.execute("""
                                        UPDATE users
                                        SET username = ?, password_hash = ?
                                        WHERE user_id = ?
                                    """, (
                                        new_username.strip(),
                                        hash_password(new_password),
                                        user_id
                                    ))
                                else:
                                    conn.execute("""
                                        UPDATE users
                                        SET username = ?
                                        WHERE user_id = ?
                                    """, (new_username.strip(), user_id))

                            st.success("Account updated!")
                            st.rerun()

                        except sqlite3.IntegrityError:
                            st.error("That username is already taken.")

            col1, col2 = st.columns(2)

            with col1:
                if account["is_active"]:
                    if st.button("Deactivate Account"):
                        with get_connection() as conn:
                            conn.execute(
                                "UPDATE users SET is_active = 0 WHERE user_id = ?",
                                (user_id,)
                            )
                        st.success("Account deactivated.")
                        st.rerun()
                else:
                    if st.button("Activate Account"):
                        with get_connection() as conn:
                            conn.execute(
                                "UPDATE users SET is_active = 1 WHERE user_id = ?",
                                (user_id,)
                            )
                        st.success("Account activated.")
                        st.rerun()

            with col2:
                if st.button("Delete Account", type="secondary"):
                    st.session_state["confirm_delete_user"] = user_id

            if st.session_state.get("confirm_delete_user") == user_id:
                st.warning("Delete this login account permanently?")
                if st.button("Confirm Delete"):
                    with get_connection() as conn:
                        conn.execute(
                            "DELETE FROM users WHERE user_id = ?",
                            (user_id,)
                        )
                    st.session_state.pop("confirm_delete_user", None)
                    st.success("Login account deleted.")
                    st.rerun()
