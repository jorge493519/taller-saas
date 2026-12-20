import streamlit as st
import utils

st.write("Probando conexión...")
try:
    conn = utils.get_db()
    st.write("✅ Conexión exitosa a Supabase")
except Exception as e:
    st.error(f"❌ Error de conexión: {e}")
