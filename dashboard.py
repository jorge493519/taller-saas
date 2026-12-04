# dashboard.py
import streamlit as st
import plotly.express as px
from datetime import datetime
from utils import get_db

def mostrar(mi_taller):
    st.subheader(f"📊 Resumen General - {mi_taller}")
    st.markdown("Vista rápida del estado de tu taller.")
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT SUM(monto) FROM facturas WHERE tenant_id = %s AND estado = 'En Tránsito (Pendiente de Calidad)'", (mi_taller,))
    por_cobrar = cursor.fetchone()[0] or 0.0
    
    cursor.execute("SELECT SUM(monto) FROM facturas WHERE tenant_id = %s AND estado = 'Pagada'", (mi_taller,))
    cobrado = cursor.fetchone()[0] or 0.0
    
    cursor.execute("SELECT SUM(cantidad) FROM recepciones WHERE tenant_id = %s", (mi_taller,))
    inventario_total = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT substr(fecha_emision, 1, 7) as mes, SUM(monto) FROM facturas WHERE tenant_id = %s AND estado = 'Pagada' GROUP BY mes ORDER BY mes ASC LIMIT 6", (mi_taller,))
    datos_grafica = cursor.fetchall()
    cursor.close()
    
    col_kpi1, col_kpi2, col_kpi3 = st.columns(3)
    with col_kpi1: st.metric(label="💵 Por Cobrar", value=f"${por_cobrar:,.2f}", delta="Facturas en Tránsito", delta_color="inverse")
    with col_kpi2: st.metric(label="✅ Cobrado", value=f"${cobrado:,.2f}", delta="Facturas Pagadas", delta_color="normal")
    with col_kpi3: st.metric(label="📦 Piezas en Almacén", value=f"{inventario_total:,}", delta="Inventario Actual", delta_color="off")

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