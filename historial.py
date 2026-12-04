# historial.py
import streamlit as st
from utils import get_db

def mostrar(mi_taller):
    st.subheader("📊 Últimos Movimientos")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT producto, lote, batch_proveedor, cantidad, fecha FROM recepciones WHERE tenant_id = %s ORDER BY id DESC LIMIT 20", (mi_taller,))
    filas = cursor.fetchall()
    cursor.close()
    
    if filas:
        for prod, lote, batch, cant, fecha in filas:
            hora = fecha[11:19]
            if cant > 0: st.text(f"📥 ENTRADA: {hora}  ·  {prod} (Lote: {lote} | Batch: {batch})  ·  +{cant} pzas")
            else: st.text(f"📤 SALIDA:  {hora}  ·  {prod} (Lote: {lote} | Batch: {batch})  ·  {cant} pzas")
    else: st.caption("Aún no hay movimientos.")