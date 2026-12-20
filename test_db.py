import streamlit as st
import psycopg2

st.write("Probando conexión con pooler...")

url =DATABASE_URL = DATABASE_URL = "postgresql://postgres.werfcoacqzyxdrjzwhng:PMn97VA6thuqj1Vp@aws-0-us-east-2.pooler.supabase.com:5432/postgres"

 

try:
    conn = psycopg2.connect(url, sslmode='require')
    st.success("✅ ¡Conexión exitosa al pooler!")
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM usuarios")
    st.write("Usuarios registrados:", cur.fetchone()[0])
    conn.close()
except Exception as e:
    st.error(f"❌ Error: {e}")
