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

    st.divider()
    st.markdown("### Detalle de facturas")
    if facturas:
        opciones_det = [(f[0], f[1] or str(f[0]), f[2]) for f in facturas]
        labels_det = [f"Folio {folio} - {cli}" for _, folio, cli in opciones_det]
        sel_det = st.selectbox("Selecciona una factura para ver su detalle", labels_det, key="sel_detalle")
        id_det = opciones_det[labels_det.index(sel_det)][0]
        cursor = conn.cursor()
        cursor.execute("SELECT concepto, cantidad, precio_unitario, subtotal FROM detalle_facturas WHERE tenant_id = %s AND factura_id = %s ORDER BY id", (mi_taller, id_det))
        lineas = cursor.fetchall()
        cursor.close()
        if lineas:
            st.dataframe(
                [{"Concepto": l[0], "Cantidad": l[1], "Precio Unitario": f"${l[2]:,.2f}", "Subtotal": f"${l[3]:,.2f}"} for l in lineas],
                use_container_width=True, hide_index=True
            )
            total_det = sum(l[3] for l in lineas)
            st.markdown(f"**Total: ${total_det:,.2f}**")
        else:
            st.info("Esta factura no tiene detalle de ventas.")
    else:
        st.info("No hay facturas registradas.")