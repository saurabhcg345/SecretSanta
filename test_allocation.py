
import streamlit as st

from database.db import initialize_database
from modules.allocation.chit_allocation import render_chit_allocation

st.set_page_config(
    page_title="Secret Santa - Chit Allocation",
    page_icon="🎅",
    layout="wide"
)

initialize_database()
render_chit_allocation()
