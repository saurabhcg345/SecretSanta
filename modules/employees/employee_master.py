
import sqlite3

import pandas as pd
import streamlit as st

from database.db import get_connection


def get_employees():
    with get_connection() as conn:
        return pd.read_sql_query(
            """
            SELECT
                employee_id,
                employee_code,
                full_name,
                gender,
                department,
                email,
                CASE
                    WHEN is_active = 1 THEN 'Active'
                    ELSE 'Inactive'
                END AS status
            FROM employees
            ORDER BY employee_id DESC
            """,
            conn
        )


def add_employee(employee_code, full_name, gender, department, email):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO employees (
                employee_code,
                full_name,
                gender,
                department,
                email
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                employee_code.strip(),
                full_name.strip(),
                gender,
                department.strip(),
                email.strip() or None
            )
        )


def update_employee(
    employee_id,
    employee_code,
    full_name,
    gender,
    department,
    email
):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE employees
            SET
                employee_code = ?,
                full_name = ?,
                gender = ?,
                department = ?,
                email = ?
            WHERE employee_id = ?
            """,
            (
                employee_code.strip(),
                full_name.strip(),
                gender,
                department.strip(),
                email.strip() or None,
                employee_id
            )
        )


def delete_employee(employee_id):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM employees WHERE employee_id = ?",
            (employee_id,)
        )


def change_employee_status(employee_id, status):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE employees
            SET is_active = ?
            WHERE employee_id = ?
            """,
            (status, employee_id)
        )


def render_employee_master():

    st.title("Employee Master")
    st.caption("Manage employee information and records.")

    employees = get_employees()

    total = len(employees)
    active = len(employees[employees["status"] == "Active"])
    inactive = total - active

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Employees", total)
    col2.metric("Active Employees", active)
    col3.metric("Inactive Employees", inactive)

    st.divider()

    tab1, tab2, tab3, tab4 = st.tabs([
        "Add Employee",
        "View Employees",
        "Edit Employee",
        "Delete Employee"
    ])

    # CREATE
    with tab1:
        st.subheader("Add New Employee")

        with st.form("add_employee_form"):

            employee_code = st.text_input("Employee ID / Code")
            full_name = st.text_input("Full Name")

            gender = st.selectbox(
                "Gender",
                ["Male", "Female", "Other", "Prefer not to say"]
            )

            department = st.text_input("Department")
            email = st.text_input("Email Address")

            submitted = st.form_submit_button(
                "Save Employee",
                use_container_width=True
            )

            if submitted:
                if not employee_code.strip() or not full_name.strip():
                    st.error("Employee Code and Full Name are required.")

                else:
                    try:
                        add_employee(
                            employee_code,
                            full_name,
                            gender,
                            department,
                            email
                        )

                        st.success("Employee added successfully!")
                        st.rerun()

                    except sqlite3.IntegrityError:
                        st.error(
                            "Employee Code or Email already exists."
                        )

    # READ
    with tab2:
        st.subheader("Employee Directory")

        if employees.empty:
            st.info("No employee records found.")

        else:
            search = st.text_input(
                "Search by Employee ID, Name or Department"
            )

            filtered = employees

            if search.strip():
                mask = employees.astype(str).apply(
                    lambda column: column.str.contains(
                        search,
                        case=False,
                        na=False
                    )
                ).any(axis=1)

                filtered = employees[mask]

            st.dataframe(
                filtered,
                use_container_width=True,
                hide_index=True
            )

    # UPDATE
    with tab3:
        st.subheader("Update Employee Details")

        if employees.empty:
            st.info("No employees available to edit.")

        else:
            employee_options = {
                f"{row['employee_code']} - {row['full_name']}":
                row["employee_id"]
                for _, row in employees.iterrows()
            }

            selected = st.selectbox(
                "Select Employee",
                list(employee_options.keys()),
                key="edit_employee"
            )

            employee_id = employee_options[selected]

            with get_connection() as conn:
                employee = conn.execute(
                    """
                    SELECT * FROM employees
                    WHERE employee_id = ?
                    """,
                    (employee_id,)
                ).fetchone()

            with st.form("edit_employee_form"):

                new_code = st.text_input(
                    "Employee Code",
                    value=employee["employee_code"]
                )

                new_name = st.text_input(
                    "Full Name",
                    value=employee["full_name"]
                )

                gender_options = [
                    "Male",
                    "Female",
                    "Other",
                    "Prefer not to say"
                ]

                current_gender = employee["gender"] or "Other"

                gender_index = (
                    gender_options.index(current_gender)
                    if current_gender in gender_options
                    else 2
                )

                new_gender = st.selectbox(
                    "Gender",
                    gender_options,
                    index=gender_index
                )

                new_department = st.text_input(
                    "Department",
                    value=employee["department"] or ""
                )

                new_email = st.text_input(
                    "Email Address",
                    value=employee["email"] or ""
                )

                updated = st.form_submit_button(
                    "Update Employee",
                    use_container_width=True
                )

                if updated:
                    if not new_code.strip() or not new_name.strip():
                        st.error(
                            "Employee Code and Full Name are required."
                        )

                    else:
                        try:
                            update_employee(
                                employee_id,
                                new_code,
                                new_name,
                                new_gender,
                                new_department,
                                new_email
                            )

                            st.success("Employee updated successfully!")
                            st.rerun()

                        except sqlite3.IntegrityError:
                            st.error(
                                "Employee Code or Email already exists."
                            )

    # DELETE
    with tab4:
        st.subheader("Delete Employee")

        if employees.empty:
            st.info("No employee records available.")

        else:
            employee_options = {
                f"{row['employee_code']} - {row['full_name']}":
                row["employee_id"]
                for _, row in employees.iterrows()
            }

            selected = st.selectbox(
                "Select Employee to Delete",
                list(employee_options.keys()),
                key="delete_employee"
            )

            employee_id = employee_options[selected]

            st.warning(
                "Deleting an employee is permanent. "
                "Records referenced by other modules cannot be deleted."
            )

            confirm = st.checkbox(
                "I confirm that I want to delete this employee."
            )

            if st.button(
                "Delete Employee",
                disabled=not confirm,
                type="primary"
            ):
                try:
                    delete_employee(employee_id)
                    st.success("Employee deleted successfully!")
                    st.rerun()

                except sqlite3.IntegrityError:
                    st.error(
                        "This employee is linked to another record. "
                        "Deactivate the employee instead."
                    )

    st.divider()

    # ACTIVATE / DEACTIVATE
    st.subheader("Employee Status Management")

    if not employees.empty:

        status_options = {
            f"{row['employee_code']} - {row['full_name']}":
            row["employee_id"]
            for _, row in employees.iterrows()
        }

        selected_status_employee = st.selectbox(
            "Select Employee",
            list(status_options.keys()),
            key="status_employee"
        )

        status_employee_id = status_options[selected_status_employee]

        current_status = employees.loc[
            employees["employee_id"] == status_employee_id,
            "status"
        ].iloc[0]

        if current_status == "Active":
            if st.button("Deactivate Employee"):
                change_employee_status(status_employee_id, 0)
                st.success("Employee deactivated.")
                st.rerun()

        else:
            if st.button("Activate Employee"):
                change_employee_status(status_employee_id, 1)
                st.success("Employee activated.")
                st.rerun()
