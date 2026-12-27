# inventario.py
import streamlit as st
import pandas as pd
from datetime import datetime
from utils import get_db

UNIDAD_LABEL = {"pza": "pza", "m": "m", "m2": "m²"}

def mostrar(mi_taller, tipo_negocio="taller"):
    st.subheader("📦 Inventario Actual")
    
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT DISTINCT nombre, unidad FROM catalogo_productos
        WHERE (tenant_id = %s OR es_global = TRUE)
        AND nombre IS NOT NULL
    """, (mi_taller,))
    unidad_por_producto = {r[0]: (r[1] or "pza") for r in cursor.fetchall()}

    if tipo_negocio == "taller":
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
        return

    # ─── MODO OFICIO ───
    cursor.execute("""
        SELECT producto, SUM(cantidad) as total 
        FROM recepciones 
        WHERE tenant_id = %s 
        GROUP BY producto 
        HAVING SUM(cantidad) > 0
        ORDER BY producto
    """, (mi_taller,))
    filas = cursor.fetchall()
    cursor.close()
    
    if filas:
        data = []
        for prod, total in filas:
            u = unidad_por_producto.get(prod, "pza")
            data.append({"Producto": prod, "Cantidad": total, "Unidad": UNIDAD_LABEL.get(u, u)})
        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.caption("El inventario está vacío.")

    st.divider()
    st.markdown("### ↩️ Devolver sobrante al inventario")
    st.caption("Registra material que sobró de un trabajo (ej. 2 m de ángulo, 3 m de lona). Se suma al stock con una nota.")

    if not filas:
        st.info("Primero necesitas tener productos en inventario para registrar sobrantes.")
        return

    opciones = [f"{p} (stock: {t} {UNIDAD_LABEL.get(unidad_por_producto.get(p, 'pza'), 'pza')})" for p, t in filas]

    with st.form("form_sobrante", clear_on_submit=True):
        prod_sel = st.selectbox("Producto", opciones, key="sob_prod")
        prod_nombre = prod_sel.rsplit(" (stock:", 1)[0]
        unidad_prod = unidad_por_producto.get(prod_nombre, "pza")
        cant_sob = st.number_input(
            f"Cantidad a devolver ({UNIDAD_LABEL.get(unidad_prod, unidad_prod)})",
            min_value=0.0, value=0.0, step=0.5, key="sob_cant"
        )
        nota_sob = st.text_input("Nota (opcional)", placeholder="Ej. Sobrante trabajo #5", key="sob_nota")
        guardar_sob = st.form_submit_button("↩️ Registrar devolución", type="primary")

    if guardar_sob:
        if cant_sob <= 0:
            st.warning("⚠️ La cantidad debe ser mayor a 0.")
        elif cant_sob < 1 and cant_sob == int(cant_sob):
            st.warning("⚠️ Si la cantidad es decimal, escríbela con cero adelante (ej. 0.5).")
        else:
            cur_check = conn.cursor()
            cur_check.execute("""
                SELECT COUNT(*) FROM recepciones
                WHERE tenant_id = %s AND producto = %s AND cantidad < 0
            """, (mi_taller, prod_nombre))
            hubo_consumo = cur_check.fetchone()[0] > 0
            cur_check.close()
            if not hubo_consumo:
                st.info("ℹ️ Nota: este producto no registra consumos previos. La devolución sumará al stock sin haber bajado antes.")
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha, unidad, nota)
                VALUES (%s, %s, '', '', %s, %s, %s, %s)
            """, (mi_taller, prod_nombre, cant_sob, datetime.now().isoformat(), unidad_prod, nota_sob or "Devolución de sobrante"))
            conn.commit()
            cursor.close()
            st.success(f"✅ Se devolvieron {cant_sob} {UNIDAD_LABEL.get(unidad_prod, unidad_prod)} de {prod_nombre} al inventario.")
            st.rerun()
