
import streamlit as st
import pandas as pd

from database.db import get_connection


def render_admin_dashboard():
    st.title("🎅 Secret Santa Dashboard")
    st.caption("Your Christmas celebration at a glance!")

    with get_connection() as conn:

        total_employees = conn.execute("""
            SELECT COUNT(*)
            FROM employees
            WHERE is_active = 1
        """).fetchone()[0]

        total_accounts = conn.execute("""
            SELECT COUNT(*)
            FROM users u
            JOIN employees e ON u.employee_id = e.employee_id
            WHERE u.is_active = 1 AND e.is_active = 1
        """).fetchone()[0]

        event = conn.execute("""
            SELECT *
            FROM events
            ORDER BY event_year DESC, event_id DESC
            LIMIT 1
        """).fetchone()

        if event:
            event_id = event["event_id"]

            total_assignments = conn.execute("""
                SELECT COUNT(*)
                FROM assignments
                WHERE event_id = ?
            """, (event_id,)).fetchone()[0]

            gift_stats = conn.execute("""
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN status = 'Received' THEN 1 ELSE 0 END)
                        AS received
                FROM gift_receipts
                WHERE event_id = ?
            """, (event_id,)).fetchone()

            total_received = gift_stats["received"] or 0
            total_pending = max(total_assignments - total_received, 0)

            gift_details = conn.execute("""
                SELECT
                    e.employee_code,
                    e.full_name,
                    gr.status,
                    gr.received_date,
                    gr.remarks,
                    gr.photo_path
                FROM assignments a
                JOIN employees e
                    ON a.giver_employee_id = e.employee_id
                LEFT JOIN gift_receipts gr
                    ON gr.employee_id = e.employee_id
                    AND gr.event_id = a.event_id
                WHERE a.event_id = ?
                ORDER BY e.full_name
            """, (event_id,)).fetchall()

        else:
            total_assignments = 0
            total_received = 0
            total_pending = 0
            gift_details = []

    # EVENT INFORMATION
    if event:
        st.subheader(
            f"🎄 {event['event_name']} - {event['event_year']}"
        )
        st.caption(f"Event status: {event['status']}")
    else:
        st.info("No Secret Santa event has been created yet.")

    # KPI CARDS
    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Active Employees", total_employees)
    c2.metric("Active Logins", total_accounts)
    c3.metric("Chits Generated", total_assignments)
    c4.metric("Gifts Received", total_received)

    st.divider()

    # GIFT PROGRESS
    st.subheader("🎁 Gift Collection Progress")

    if total_assignments:
        percentage = total_received / total_assignments

        st.progress(percentage)

        p1, p2, p3 = st.columns(3)

        p1.metric("Received", total_received)
        p2.metric("Pending", total_pending)
        p3.metric("Completion", f"{percentage:.0%}")

    else:
        st.info("Generate Secret Santa assignments to see gift progress.")

    st.divider()

    # EMPLOYEE STATUS
    st.subheader("👥 Employee Gift Status")

    if gift_details:
        df = pd.DataFrame([
            {
                "Employee ID": row["employee_code"],
                "Employee": row["full_name"],
                "Gift Status": row["status"] or "Pending",
                "Received Date": row["received_date"] or "-",
            }
            for row in gift_details
        ])

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No employee gift records available yet.")

    st.divider()

    # GIFT PHOTO GALLERY
    st.subheader("📸 Christmas Gift Gallery")

    if gift_details:
        from pathlib import Path

        base_dir = Path(__file__).resolve().parents[2]

        photos = [
            row for row in gift_details
            if row["photo_path"]
        ]

        if photos:
            columns = st.columns(3)

            for index, row in enumerate(photos):
                photo_path = base_dir / row["photo_path"]

                if photo_path.exists():
                    with columns[index % 3]:
                        st.image(
                            str(photo_path),
                            use_container_width=True
                        )
                        st.markdown(f"**{row['full_name']}**")
                        st.caption(row["remarks"] or "A Christmas surprise!")
        else:
            st.info("No gift photographs uploaded yet.")
    else:
        st.info("Gift photographs will appear here after uploads.")
