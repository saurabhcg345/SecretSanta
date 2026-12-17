
import streamlit as st

from database.db import initialize_database, get_connection
from modules.auth.login import verify_password, hash_password
from modules.employees.employee_master import render_employee_master
from modules.auth.user_management import render_user_management
from modules.allocation.chit_allocation import render_chit_allocation
from modules.allocation.employee_reveal import render_employee_reveal
from modules.gifts.gift_tracker import (
    render_employee_gift_tracker,
    render_admin_gift_tracker
)
from modules.dashboard.admin_dashboard import render_admin_dashboard


st.set_page_config(
    page_title="Secret Santa",
    page_icon="🎅",
    layout="wide"
)

initialize_database()


def ensure_cloud_admin():
    if "admin" not in st.secrets:
        return

    username = st.secrets["admin"]["username"].strip()
    password = st.secrets["admin"]["password"]

    with get_connection() as conn:
        admin_role = conn.execute("""
            SELECT role_id FROM roles
            WHERE role_name = 'Admin'
        """).fetchone()

        if not admin_role:
            return

        existing_admin = conn.execute("""
            SELECT user_id FROM users
            WHERE role_id = ?
        """, (admin_role["role_id"],)).fetchone()

        if existing_admin:
            return

        conn.execute("""
            INSERT INTO users (
                employee_id,
                username,
                password_hash,
                role_id
            )
            VALUES (NULL, ?, ?, ?)
        """, (
            username,
            hash_password(password),
            admin_role["role_id"]
        ))


ensure_cloud_admin()


def load_css():
    from pathlib import Path

    css_path = Path(__file__).parent / "assets" / "css" / "style.css"

    with open(css_path, encoding="utf-8") as f:
        st.markdown(
            f"<style>{f.read()}</style>",
            unsafe_allow_html=True
        )


load_css()


def login_user(username, password):
    with get_connection() as conn:
        user = conn.execute("""
            SELECT
                u.user_id,
                u.employee_id,
                u.username,
                u.password_hash,
                u.is_active,
                r.role_name,
                e.full_name
            FROM users u
            JOIN roles r ON u.role_id = r.role_id
            LEFT JOIN employees e ON u.employee_id = e.employee_id
            WHERE u.username = ?
        """, (username.strip(),)).fetchone()

    if not user or not user["is_active"]:
        return None

    if not verify_password(password, user["password_hash"]):
        return None

    return dict(user)


def show_login():
    st.markdown(
        "<h1 style='text-align:center'>🎅 Secret Santa 🎄</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<p style='text-align:center'>Spread joy. Keep secrets. "
        "Make Christmas magical!</p>",
        unsafe_allow_html=True
    )

    st.divider()

    col1, col2, col3 = st.columns([1, 1.2, 1])

    with col2:
        st.subheader("Login to Your Account")

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")

            submitted = st.form_submit_button(
                "Login 🎁",
                use_container_width=True
            )

            if submitted:
                user = login_user(username, password)

                if user:
                    st.session_state["user"] = user
                    st.rerun()
                else:
                    st.error("Invalid username or password.")


def show_employee_home(user):
    st.title("🎄 Welcome to Secret Santa!")

    name = user.get("full_name") or user["username"]

    st.subheader(f"Hello, {name}! 🎅")
    st.write("The Christmas magic starts here!")

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🎁 Your Secret Santa")
        st.write(
            "Your secret assignment is waiting. "
            "Visit My Secret Santa to reveal your recipient."
        )

    with col2:
        st.markdown("### 📸 Gift Celebration")
        st.write(
            "Once you receive your gift, visit My Gift Receipt "
            "to upload a photograph and share the moment."
        )

    st.divider()

    st.success(
        "Spread joy. Keep secrets. Make Christmas magical! ❤️"
    )


def main():
    if "user" not in st.session_state:
        show_login()
        return

    user = st.session_state["user"]

    with st.sidebar:
        st.title("🎅 Secret Santa")

        st.write(
            f"Welcome, **{user.get('full_name') or user['username']}**"
        )

        st.caption(f"Role: {user['role_name']}")
        st.divider()

        if user["role_name"] == "Admin":
            page = st.radio(
                "Navigation",
                [
                    "Dashboard",
                    "Employee Master",
                    "Login Management",
                    "Chit Allocation",
                    "Gift Monitoring"
                ]
            )

        else:
            page = st.radio(
                "Navigation",
                [
                    "Home",
                    "My Secret Santa",
                    "My Gift Receipt"
                ]
            )

        st.divider()

        if st.button("Logout", use_container_width=True):
            st.session_state.pop("user", None)
            st.rerun()

    if user["role_name"] == "Admin":

        if page == "Dashboard":
            render_admin_dashboard()

        elif page == "Employee Master":
            render_employee_master()

        elif page == "Login Management":
            render_user_management()

        elif page == "Chit Allocation":
            render_chit_allocation()

        elif page == "Gift Monitoring":
            render_admin_gift_tracker()

    elif user["role_name"] == "Employee":

        if page == "Home":
            show_employee_home(user)

        elif page == "My Secret Santa":
            render_employee_reveal(user["employee_id"])

        elif page == "My Gift Receipt":
            render_employee_gift_tracker(user["employee_id"])

    else:
        st.error("Your account does not have a valid application role.")


if __name__ == "__main__":
    main()
