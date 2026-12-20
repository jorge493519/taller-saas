import streamlit as st
import utils
import yaml
from yaml.loader import SafeLoader
import streamlit_authenticator as stauth
from datetime import datetime

st.set_page_config(page_title="Taller SaaS", page_icon="🏭", layout="wide")
st.write("set_page_config OK")

conn = utils.get_db()
st.write("get_db OK")

with open('auth_config.yaml') as file:
    config = yaml.load(file, Loader=SafeLoader)
st.write("auth_config OK")

st.write("config:", config)

st.title("Prueba login")
