
import streamlit as st

from database.db import get_connection


def render_employee_reveal(employee_id):
    st.title("🎅 Your Secret Santa")
    st.caption("Shhh... this is your little Christmas secret!")

    with get_connection() as conn:
        event = conn.execute("""
            SELECT event_id, event_name, event_year
            FROM events
            WHERE status = 'Allocated'
            ORDER BY event_year DESC, event_id DESC
            LIMIT 1
        """).fetchone()

        if not event:
            st.info("Secret Santa assignments are not ready yet.")
            return

        assignment = conn.execute("""
            SELECT receiver.full_name
            FROM assignments a
            JOIN employees receiver
                ON a.receiver_employee_id = receiver.employee_id
            WHERE a.event_id = ?
              AND a.giver_employee_id = ?
        """, (event["event_id"], employee_id)).fetchone()

    if not assignment:
        st.warning("No Secret Santa assignment was found for your account.")
        return

    st.subheader(f"{event['event_name']} - {event['event_year']}")
    st.write("Your mission: secretly make someone smile! 🎁")

    state_key = f"secret_revealed_{event['event_id']}_{employee_id}"

    if not st.session_state.get(state_key, False):
        if st.button(
            "🎁 Reveal My Secret Santa",
            use_container_width=True
        ):
            st.session_state[state_key] = True
            st.rerun()

    else:
        st.success("Your secret recipient is...")

        st.markdown(
            f"""
            <div style="
                background-color: #14532d;
                color: white;
                padding: 30px;
                border-radius: 15px;
                text-align: center;
                font-size: 28px;
                font-weight: bold;
            ">
                🎄 {assignment['full_name']} 🎄
            </div>
            """,
            unsafe_allow_html=True
        )

        st.caption("Keep this name secret. Don't spoil the surprise! 🤫")


if __name__ == "__main__":
    st.error(
        "This module must be opened through the employee login system."
    )
