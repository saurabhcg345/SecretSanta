import streamlit as st

from database.db import initialize_database
from modules.auth.user_management import render_user_management

st.set_page_config(
    page_title="Secret Santa - User Management",
    page_icon="🎅",
    layout="wide"
)

initialize_database()
render_user_management()