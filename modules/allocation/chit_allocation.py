
import random
import streamlit as st

from database.db import get_connection


def get_events():
    with get_connection() as conn:
        return conn.execute("""
            SELECT * FROM events
            ORDER BY event_year DESC, event_id DESC
        """).fetchall()


def create_event(event_name, event_year):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO events (event_name, event_year, status)
            VALUES (?, ?, 'Draft')
        """, (event_name, event_year))


def update_event(event_id, event_name, event_year):
    with get_connection() as conn:
        conn.execute("""
            UPDATE events
            SET event_name = ?, event_year = ?
            WHERE event_id = ? AND status = 'Draft'
        """, (event_name, event_year, event_id))


def delete_event(event_id):
    with get_connection() as conn:
        conn.execute("""
            DELETE FROM events
            WHERE event_id = ? AND status = 'Draft'
        """, (event_id,))


def generate_assignments(event_id):
    with get_connection() as conn:
        employees = conn.execute("""
            SELECT e.employee_id
            FROM employees e
            JOIN users u ON e.employee_id = u.employee_id
            WHERE e.is_active = 1 AND u.is_active = 1
            ORDER BY e.employee_id
        """).fetchall()

        employee_ids = [e["employee_id"] for e in employees]

        if len(employee_ids) < 2:
            return False, "At least two active employees with login accounts are required."

        existing = conn.execute("""
            SELECT COUNT(*) AS total
            FROM assignments
            WHERE event_id = ?
        """, (event_id,)).fetchone()["total"]

        if existing:
            return False, "Assignments have already been generated for this event."

        receivers = employee_ids.copy()

        # Keep shuffling until nobody is assigned to themselves.
        while True:
            random.shuffle(receivers)
            if all(
                giver != receiver
                for giver, receiver in zip(employee_ids, receivers)
            ):
                break

        for giver, receiver in zip(employee_ids, receivers):
            conn.execute("""
                INSERT INTO assignments (
                    event_id, giver_employee_id, receiver_employee_id
                )
                VALUES (?, ?, ?)
            """, (event_id, giver, receiver))

        conn.execute("""
            UPDATE events
            SET status = 'Allocated'
            WHERE event_id = ?
        """, (event_id,))

    return True, "Secret assignments generated successfully!"


def get_assignments(event_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                giver.full_name AS giver,
                receiver.full_name AS receiver,
                giver.employee_code
            FROM assignments a
            JOIN employees giver
                ON a.giver_employee_id = giver.employee_id
            JOIN employees receiver
                ON a.receiver_employee_id = receiver.employee_id
            WHERE a.event_id = ?
            ORDER BY giver.full_name
        """, (event_id,)).fetchall()


def render_chit_allocation():
    st.title("🎅 Secret Chit Allocation")
    st.caption("Let the Christmas mystery begin!")

    tab1, tab2 = st.tabs(["Create Event", "Manage Events & Chits"])

    # CREATE EVENT
    with tab1:
        st.subheader("Create Secret Santa Event")

        with st.form("create_event_form"):
            event_name = st.text_input(
                "Event Name",
                value="Secret Santa"
            )
            event_year = st.number_input(
                "Event Year",
                min_value=2026,
                max_value=2100,
                value=2026,
                step=1
            )

            submitted = st.form_submit_button(
                "Create Event",
                use_container_width=True
            )

            if submitted:
                if not event_name.strip():
                    st.error("Please enter an event name.")
                else:
                    create_event(event_name.strip(), int(event_year))
                    st.success("Event created!")
                    st.rerun()

    # MANAGE EVENTS
    with tab2:
        st.subheader("Events")

        events = get_events()

        if not events:
            st.info("No events created yet. Create your first event!")
            return

        event_options = {
            f"{e['event_name']} ({e['event_year']}) - {e['status']}":
            e["event_id"]
            for e in events
        }

        selected_label = st.selectbox(
            "Select Event",
            list(event_options.keys())
        )

        event_id = event_options[selected_label]

        with get_connection() as conn:
            event = conn.execute("""
                SELECT * FROM events WHERE event_id = ?
            """, (event_id,)).fetchone()

        st.divider()

        if event["status"] == "Draft":
            st.subheader("Edit Event")

            with st.form("edit_event_form"):
                new_name = st.text_input(
                    "Event Name",
                    value=event["event_name"]
                )
                new_year = st.number_input(
                    "Event Year",
                    min_value=2026,
                    max_value=2100,
                    value=int(event["event_year"]),
                    step=1
                )

                update = st.form_submit_button("Update Event")

                if update:
                    if not new_name.strip():
                        st.error("Event name is required.")
                    else:
                        update_event(
                            event_id, new_name.strip(), int(new_year)
                        )
                        st.success("Event updated!")
                        st.rerun()

            if st.button("Delete Draft Event"):
                delete_event(event_id)
                st.success("Event deleted.")
                st.rerun()

        st.divider()
        st.subheader("Generate Secret Chits")

        if event["status"] == "Draft":
            st.warning(
                "This will randomly assign every active employee "
                "with an active login account."
            )

            if st.button("🎲 Generate Random Assignments"):
                success, message = generate_assignments(event_id)

                if success:
                    st.success(message)
                else:
                    st.error(message)

                st.rerun()

        else:
            st.success("Assignments have been generated.")

        # ADMIN VIEW
        assignments = get_assignments(event_id)

        if assignments:
            st.divider()
            st.subheader("Admin Assignment List")

            st.dataframe(
                [
                    {
                        "Employee Giving Gift": a["giver"],
                        "Secret Recipient": a["receiver"]
                    }
                    for a in assignments
                ],
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Admin view only. Employees will get their own "
                "secret assignment in a later step."
            )
