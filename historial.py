# historial.py
import streamlit as st
from utils import get_db

UNIDAD_LABEL = {"pza": "pza", "m": "m", "m2": "m²"}

def mostrar(mi_taller):
    st.subheader("📊 Últimos Movimientos")
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT DISTINCT nombre, unidad FROM catalogo_productos
        WHERE (tenant_id = %s OR es_global = TRUE)
        AND nombre IS NOT NULL
    """, (mi_taller,))
    unidad_por_producto = {r[0]: (r[1] or "pza") for r in cursor.fetchall()}

    cursor.execute("""
        SELECT producto, lote, batch_proveedor, cantidad, fecha, unidad, nota
        FROM recepciones
        WHERE tenant_id = %s
        ORDER BY id DESC
        LIMIT 20
    """, (mi_taller,))
    filas = cursor.fetchall()
    cursor.close()

    if filas:
        for prod, lote, batch, cant, fecha, unidad, nota in filas:
            hora = fecha[11:19] if fecha and len(fecha) >= 19 else str(fecha)[:19]
            u = unidad or unidad_por_producto.get(prod, "pza")
            label_u = UNIDAD_LABEL.get(u, u)
            lote_txt = lote if lote else "—"
            batch_txt = batch if batch else "—"
            nota_txt = f"  ·  📝 {nota}" if nota else ""
            if cant > 0:
                st.text(f"📥 ENTRADA: {hora}  ·  {prod} (Lote: {lote_txt} | Batch: {batch_txt})  ·  +{cant} {label_u}{nota_txt}")
            else:
                st.text(f"📤 SALIDA:  {hora}  ·  {prod} (Lote: {lote_txt} | Batch: {batch_txt})  ·  {cant} {label_u}{nota_txt}")
    else:
        st.caption("Aún no hay movimientos.")
