# inventario.py
import streamlit as st
import pandas as pd
from utils import get_db

def mostrar(mi_taller):
    st.subheader("📦 Inventario Actual")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT producto, lote, batch_proveedor, SUM(cantidad) as total 
        FROM recepciones 
        WHERE tenant_id = %s 
        GROUP BY producto, lote, batch_proveedor 
        HAVING SUM(cantidad) > 0
    """, (mi_taller,))
    filas = cursor.fetchall()
    cursor.close()
    
    if filas:
        df = pd.DataFrame(filas, columns=["Producto", "Lote Interno", "Batch Proveedor", "Cantidad"])
        
        def color_pt(row):
            if '+' in str(row['Producto']):
                return ['background-color: #d4edda; color: #155724; font-weight: bold'] * len(row)
            return [''] * len(row)
        
        df_styled = df.style.apply(color_pt, axis=1)
        st.dataframe(df_styled, use_container_width=True, hide_index=True)
    else:
        st.caption("El inventario está vacío.")