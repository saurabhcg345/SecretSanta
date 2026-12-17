import streamlit as st

from database.db import initialize_database
from modules.employees.employee_master import render_employee_master

st.set_page_config(
    page_title="Secret Santa - Employee Master",
    page_icon="🎅",
    layout="wide"
)

initialize_database()
render_employee_master()