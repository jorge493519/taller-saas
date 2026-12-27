# dashboard.py
import streamlit as st
import plotly.express as px
from datetime import datetime
from utils import get_db

UNIDAD_LABEL = {"pza": "pza", "m": "m", "m2": "m²"}

def mostrar(mi_taller):
    st.subheader(f"📊 Resumen General - {mi_taller}")
    st.markdown("Vista rápida del estado de tu taller.")
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT SUM(monto) FROM facturas WHERE tenant_id = %s AND estado = 'En Tránsito (Pendiente de Calidad)'", (mi_taller,))
    por_cobrar = cursor.fetchone()[0] or 0.0
    
    cursor.execute("SELECT SUM(monto) FROM facturas WHERE tenant_id = %s AND estado = 'Pagada'", (mi_taller,))
    cobrado = cursor.fetchone()[0] or 0.0
    
    cursor.execute("""
        SELECT producto, SUM(cantidad) as total 
        FROM recepciones 
        WHERE tenant_id = %s 
        GROUP BY producto 
        HAVING SUM(cantidad) > 0
        ORDER BY producto
    """, (mi_taller,))
    filas_inv = cursor.fetchall()

    cursor.execute("""
        SELECT DISTINCT nombre, unidad FROM catalogo_productos
        WHERE (tenant_id = %s OR es_global = TRUE)
        AND nombre IS NOT NULL
    """, (mi_taller,))
    unidad_por_producto = {r[0]: (r[1] or "pza") for r in cursor.fetchall()}

    cursor.execute("SELECT substr(fecha_emision, 1, 7) as mes, SUM(monto) FROM facturas WHERE tenant_id = %s AND estado = 'Pagada' GROUP BY mes ORDER BY mes ASC LIMIT 6", (mi_taller,))
    datos_grafica = cursor.fetchall()
    cursor.close()
    
    col_kpi1, col_kpi2 = st.columns(2)
    with col_kpi1: st.metric(label="💵 Por Cobrar", value=f"${por_cobrar:,.2f}", delta="Facturas en Tránsito", delta_color="inverse")
    with col_kpi2: st.metric(label="✅ Cobrado", value=f"${cobrado:,.2f}", delta="Facturas Pagadas", delta_color="normal")

    st.divider()
    st.markdown("### 📦 Inventario Actual")
    if filas_inv:
        with st.expander("🔍 Ver detalle del inventario (clic para abrir)", expanded=False):
            data_inv = []
            for prod, total in filas_inv:
                u = unidad_por_producto.get(prod, "pza")
                data_inv.append({"Producto": prod, "Cantidad": total, "Unidad": UNIDAD_LABEL.get(u, u)})
            st.dataframe(data_inv, use_container_width=True, hide_index=True)
    else:
        st.info("El inventario está vacío.")

    st.divider()
    st.markdown("### 📈 Tendencia de Ingresos (Facturas Pagadas)")
    if datos_grafica:
        meses = [d[0] for d in datos_grafica]; montos = [d[1] for d in datos_grafica]
        fig = px.bar(x=meses, y=montos, text=montos, color_discrete_sequence=["#2563EB"])
        fig.update_traces(texttemplate='$%{text:,.0f}', textposition='outside', width=0.4)
        fig.update_layout(xaxis_title="Mes", yaxis_title="Monto ($)", showlegend=False, height=350, xaxis_type='category')
        st.plotly_chart(fig, use_container_width=True)
    else: st.info("Aún no hay ingresos registrados.")

    st.divider()
    st.markdown("### ⚠️ Facturas Vencidas")
    hoy_str = datetime.now().strftime("%Y-%m-%d")
    cursor = conn.cursor()
    cursor.execute("SELECT cliente, monto, fecha_pago FROM facturas WHERE tenant_id = %s AND estado != 'Pagada' AND fecha_pago < %s", (mi_taller, hoy_str))
    vencidas = cursor.fetchall()
    cursor.close()
    
    if vencidas:
        for v in vencidas: st.error(f"🔴 **{v[0]}** te debe **${v[1]:,.2f}**. Vencimiento: {v[2]}")
    else: st.success("🟢 Todo en orden. No hay facturas vencidas por cobrar.")
