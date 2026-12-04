# facturacion.py
import streamlit as st
from datetime import datetime
from utils import get_db

def mostrar(mi_taller):
    st.subheader("💵 Facturación y Cobranza")
    st.markdown("### Facturas del taller")
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, folio_real, cliente, monto, fecha_emision, fecha_pago, fecha_pago_real, estado FROM facturas WHERE tenant_id = %s ORDER BY id DESC", (mi_taller,))
    facturas = cursor.fetchall()
    cursor.close()
    
    if facturas:
        lista_facturas = [{"Folio": f[1] if f[1] else f[0], "Cliente": f[2], "Monto": f"${f[3]:,.2f}", "Emisión": f[4], "Vencimiento": f[5], "Fecha Pago Real": f[6] if f[6] else "-", "Estado": "🟡 En Tránsito" if f[7] == "En Tránsito (Pendiente de Calidad)" else ("🟢 Aprobado" if f[7] == "Aprobado por Calidad" else "🔵 Pagada")} for f in facturas]
        st.dataframe(lista_facturas, use_container_width=True, hide_index=True)
        st.divider()
    
    st.markdown("### Actualizar Factura")
    with st.form("form_actualizar_factura"):
        if not facturas:
            st.info("No hay facturas para actualizar.")
        else:
            opciones = [(f[0], f[1] or str(f[0]), f[2]) for f in facturas]
            labels = [f"Folio {folio} - {cli}" for _, folio, cli in opciones]
            sel = st.selectbox("Selecciona la factura a actualizar", labels)
            id_factura = opciones[labels.index(sel)][0]
            
            col_estado, col_fecha = st.columns(2)
            with col_estado: nuevo_estado = st.selectbox("Cambiar Estado", ["Aprobado por Calidad", "Pagada"])
            with col_fecha: fecha_real = st.date_input("Fecha real de pago", value=datetime.now())
            
            actualizar = st.form_submit_button("✅ Actualizar Factura")
            
            if actualizar:
                cursor = conn.cursor()
                if nuevo_estado == "Pagada":
                    cursor.execute("UPDATE facturas SET estado = %s, fecha_pago_real = %s WHERE id = %s AND tenant_id = %s", (nuevo_estado, fecha_real.strftime("%Y-%m-%d"), id_factura, mi_taller))
                else:
                    cursor.execute("UPDATE facturas SET estado = %s WHERE id = %s AND tenant_id = %s", (nuevo_estado, id_factura, mi_taller))
                conn.commit()
                cursor.close()
                st.success("✅ Factura actualizada."); st.rerun()