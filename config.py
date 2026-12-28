# config.py
import streamlit as st
import base64
from datetime import datetime
from utils import get_db

def mostrar(mi_taller):
    st.subheader("⚙️ Configuración del Taller")
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT nombre_comercial, direccion, telefono, email, logo_base64, folio_prefijo, folio_siguiente
        FROM config_taller WHERE tenant_id = %s
    """, (mi_taller,))
    row = cursor.fetchone()

    if row:
        nombre_comercial, direccion, telefono, email, logo_base64, folio_prefijo, folio_siguiente = row
    else:
        nombre_comercial = ""
        direccion = ""
        telefono = ""
        email = ""
        logo_base64 = None
        folio_prefijo = "OT"
        folio_siguiente = 1

    # Logo actual
    if logo_base64:
        st.markdown("**Logo actual:**")
        try:
            st.image(base64.b64decode(logo_base64), width=200)
        except Exception:
            st.info("No se pudo mostrar el logo.")

    with st.form("form_config_taller"):
        st.markdown("### Datos del taller")
        col1, col2 = st.columns(2)
        with col1:
            nombre_comercial = st.text_input("Nombre comercial", value=nombre_comercial or "")
            direccion = st.text_input("Dirección", value=direccion or "")
            telefono = st.text_input("Teléfono", value=telefono or "")
        with col2:
            email = st.text_input("Email", value=email or "")
            folio_prefijo = st.text_input("Prefijo de folio (ej. PAIL, HERR, IMP)", value=folio_prefijo or "OT")
            folio_siguiente = st.number_input("Siguiente folio #", min_value=1, value=int(folio_siguiente or 1), step=1)
        guardar = st.form_submit_button("💾 Guardar configuración", type="primary")

    if guardar:
        cursor.execute("""
            INSERT INTO config_taller (tenant_id, nombre_comercial, direccion, telefono, email, folio_prefijo, folio_siguiente)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (tenant_id) DO UPDATE SET
                nombre_comercial = EXCLUDED.nombre_comercial,
                direccion = EXCLUDED.direccion,
                telefono = EXCLUDED.telefono,
                email = EXCLUDED.email,
                folio_prefijo = EXCLUDED.folio_prefijo,
                folio_siguiente = EXCLUDED.folio_siguiente
        """, (mi_taller, nombre_comercial, direccion, telefono, email, folio_prefijo, int(folio_siguiente)))
        conn.commit()
        st.success("✅ Configuración guardada.")
        st.rerun()

    st.divider()
    st.markdown("### Logo del taller")
    st.caption("Sube tu logo (PNG o JPG). Se usará en las hojas de trabajo y en la marca de agua.")
    archivo = st.file_uploader("Subir logo", type=["png", "jpg", "jpeg"], key="logo_uploader")
    if archivo is not None:
        if st.button("📤 Guardar logo", type="primary"):
            try:
                data = archivo.read()
                b64 = base64.b64encode(data).decode("utf-8")
                cursor.execute("""
                    INSERT INTO config_taller (tenant_id, logo_base64)
                    VALUES (%s, %s)
                    ON CONFLICT (tenant_id) DO UPDATE SET logo_base64 = EXCLUDED.logo_base64
                """, (mi_taller, b64))
                conn.commit()
                st.success("✅ Logo guardado.")
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error al guardar logo: {e}")

    cursor.close()
