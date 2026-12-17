
import uuid
from pathlib import Path

import streamlit as st

from database.db import get_connection


BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "uploads" / "gifts"


def get_active_event():
    with get_connection() as conn:
        return conn.execute("""
            SELECT event_id, event_name, event_year
            FROM events
            WHERE status = 'Allocated'
            ORDER BY event_year DESC, event_id DESC
            LIMIT 1
        """).fetchone()


def save_gift_receipt(employee_id, event_id, photo, received_date, remarks):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    photo_path = None

    if photo is not None:
        extension = Path(photo.name).suffix.lower()

        if extension not in [".jpg", ".jpeg", ".png", ".webp"]:
            raise ValueError("Unsupported image format.")

        filename = f"{uuid.uuid4().hex}{extension}"
        destination = UPLOAD_DIR / filename
        destination.write_bytes(photo.getvalue())

        photo_path = str(destination.relative_to(BASE_DIR))

    with get_connection() as conn:
        existing = conn.execute("""
            SELECT photo_path
            FROM gift_receipts
            WHERE event_id = ? AND employee_id = ?
        """, (event_id, employee_id)).fetchone()

        if photo_path is None and existing:
            photo_path = existing["photo_path"]

        conn.execute("""
            INSERT INTO gift_receipts (
                event_id,
                employee_id,
                photo_path,
                received_date,
                remarks,
                status,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, 'Received', CURRENT_TIMESTAMP)
            ON CONFLICT(event_id, employee_id)
            DO UPDATE SET
                photo_path = excluded.photo_path,
                received_date = excluded.received_date,
                remarks = excluded.remarks,
                status = 'Received',
                updated_at = CURRENT_TIMESTAMP
        """, (
            event_id,
            employee_id,
            photo_path,
            received_date.isoformat(),
            remarks.strip()
        ))


def render_employee_gift_tracker(employee_id):
    st.title("🎁 My Gift Receipt")
    st.caption("The best part of Secret Santa!")

    event = get_active_event()

    if not event:
        st.info("No active Secret Santa event is available.")
        return

    with get_connection() as conn:
        receipt = conn.execute("""
            SELECT *
            FROM gift_receipts
            WHERE event_id = ? AND employee_id = ?
        """, (event["event_id"], employee_id)).fetchone()

    st.subheader(f"{event['event_name']} - {event['event_year']}")

    if receipt and receipt["photo_path"]:
        photo_path = BASE_DIR / receipt["photo_path"]

        if photo_path.exists():
            st.image(
                str(photo_path),
                caption="Your Secret Santa gift",
                width=350
            )

    with st.form("gift_receipt_form"):
        st.subheader("Record Your Gift")

        photo = st.file_uploader(
            "Upload Gift Photo",
            type=["jpg", "jpeg", "png", "webp"]
        )

        existing_date = (
            receipt["received_date"] if receipt else None
        )

        from datetime import date

        default_date = (
            date.fromisoformat(existing_date)
            if existing_date else date.today()
        )

        received_date = st.date_input(
            "Date Received",
            value=default_date
        )

        remarks = st.text_area(
            "Remarks",
            value=receipt["remarks"] if receipt else "",
            placeholder="Write something fun about your gift!"
        )

        submitted = st.form_submit_button(
            "Save Gift Details 🎄",
            use_container_width=True
        )

        if submitted:
            try:
                save_gift_receipt(
                    employee_id,
                    event["event_id"],
                    photo,
                    received_date,
                    remarks
                )

                st.success("Your gift details have been saved!")
                st.rerun()

            except Exception as error:
                st.error(f"Could not save gift details: {error}")

    if receipt:
        st.success("Your gift receipt is recorded!")


def render_admin_gift_tracker():
    st.title("🎁 Gift Receipt Monitoring")
    st.caption("See how the Christmas celebrations are going!")

    event = get_active_event()

    if not event:
        st.info("No active Secret Santa event found.")
        return

    with get_connection() as conn:
        employees = conn.execute("""
            SELECT
                e.employee_code,
                e.full_name,
                gr.received_date,
                gr.remarks,
                gr.photo_path,
                gr.status
            FROM employees e
            JOIN users u ON e.employee_id = u.employee_id
            LEFT JOIN gift_receipts gr
                ON gr.employee_id = e.employee_id
                AND gr.event_id = ?
            WHERE e.is_active = 1 AND u.is_active = 1
            ORDER BY e.full_name
        """, (event["event_id"],)).fetchall()

    total = len(employees)
    received = sum(
        1 for e in employees if e["status"] == "Received"
    )
    pending = total - received

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Employees", total)
    c2.metric("Gifts Received", received)
    c3.metric("Pending", pending)

    st.divider()

    st.dataframe(
        [
            {
                "Employee ID": e["employee_code"],
                "Employee": e["full_name"],
                "Status": e["status"] or "Pending",
                "Received Date": e["received_date"] or "-",
                "Remarks": e["remarks"] or "-"
            }
            for e in employees
        ],
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Gift Photos")

    for employee in employees:
        if employee["photo_path"]:
            photo_path = BASE_DIR / employee["photo_path"]

            if photo_path.exists():
                with st.expander(employee["full_name"]):
                    st.image(str(photo_path), width=300)
                    st.caption(employee["remarks"] or "No remarks")
