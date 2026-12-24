# recibos.py
import streamlit as st
from datetime import datetime
from utils import get_db

UNIDAD_LABEL = {"pza": "pza", "m": "m", "m2": "m²"}

def mostrar(mi_taller, lista_productos_mp, tipo_negocio="taller"):
    conn = get_db()
    cursor = conn.cursor()

    if tipo_negocio == "taller":
        st.subheader("Entrada de Materia Prima")
        metodo_escaneo = st.radio("Elige el método de entrada:", ["⌨️ Manual / Lector USB", "📷 Usar Cámara"], horizontal=True)
        
        col1, col2 = st.columns(2)
        
        if metodo_escaneo == "⌨️ Manual / Lector USB":
            with col1:
                st.markdown("### Recepción Manual")
                with st.form("form_manual", clear_on_submit=True):
                    prod_m = st.selectbox("Producto (Materia Prima)", lista_productos_mp)
                    lote_m = st.text_input("Lote Interno (Ej. AñoMesDia)")
                    batch_m = st.text_input("Batch Proveedor (Ej. B-2026-031)")
                    cant_m = st.number_input("Cantidad", min_value=1, value=100)
                    guardar_manual = st.form_submit_button("💾 Guardar", type="primary")
                
                if guardar_manual and lote_m and batch_m:
                    cursor.execute(
                        "INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha) VALUES (%s, %s, %s, %s, %s, %s)", 
                        (mi_taller, prod_m, lote_m, batch_m, cant_m, datetime.now().isoformat())
                    )
                    conn.commit()
                    cursor.close()
                    st.success("✅ Guardado")
                    st.balloons()
                    
            with col2:
                st.markdown("### Escanear Código")
                codigo = st.text_input("Escanea aquí", placeholder="GC|MP|H-200|L-001|B-2026-031|500", label_visibility="collapsed")
                if codigo:
                    partes = codigo.split("|")
                    if len(partes) == 6 and partes[0] == "GC":
                        producto, lote, batch = partes[2], partes[3], partes[4]
                        cantidad = int(partes[5]) if partes[5].isdigit() else 0
                        st.success(f"✅ {producto} | Lote: {lote} | Batch: {batch} | {cantidad} pzas")
                        if st.button("💾 Confirmar Entrada", type="primary"):
                            cursor.execute(
                                "INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha) VALUES (%s, %s, %s, %s, %s, %s)", 
                                (mi_taller, producto, lote, batch, cantidad, datetime.now().isoformat())
                            )
                            conn.commit()
                            cursor.close()
                            st.success("✅ Guardado")
                            st.balloons()
                    else:
                        st.error("❌ Formato no válido")
    else:
        # Modo Oficio: dos selectores (Categoría → Producto)
        st.subheader("📥 Recibir material")
        
        # Obtener categorías disponibles (globales filtradas por tipo_negocio + propias)
        cursor.execute("""
            SELECT DISTINCT categoria FROM catalogo_productos 
            WHERE (tenant_id = %s OR (es_global = TRUE AND tipo_negocio = %s)) 
            AND categoria IS NOT NULL
            ORDER BY categoria
        """, (mi_taller, tipo_negocio))
        categorias = [c[0] for c in cursor.fetchall()]
        
        if not categorias:
            st.warning("⚠️ No hay categorías configuradas. Ve a Catálogos primero.")
            cursor.close()
            return
        
        # Selector de categoría FUERA del form
        categoria_sel = st.selectbox("Categoría", categorias, key="rec_cat")
        
        # Productos de esa categoría (con su unidad)
        cursor.execute("""
            SELECT nombre, unidad FROM catalogo_productos 
            WHERE (tenant_id = %s OR (es_global = TRUE AND tipo_negocio = %s)) 
            AND categoria = %s 
            AND tipo = 'MP'
            ORDER BY nombre
        """, (mi_taller, tipo_negocio, categoria_sel))
        productos_cat = cursor.fetchall()
        
        if not productos_cat:
            st.warning(f"No hay productos de tipo MP en {categoria_sel}.")
            cursor.close()
            return
        
        prods_dict = {p[0]: (p[1] or "pza") for p in productos_cat}
        prod = st.selectbox("Producto", list(prods_dict.keys()), key="rec_prod")
        unidad = prods_dict[prod]
        label_u = UNIDAD_LABEL.get(unidad, unidad)
        
        with st.form("form_recibir_oficio", clear_on_submit=True):
            cant = st.number_input(f"Cantidad ({label_u})", min_value=0.0, value=1.0, step=0.5, key="rec_cant")
            nota = st.text_input("Nota (opcional) — ej. Rollo 100m, sobrante trabajo #5", key="rec_nota")
            guardar = st.form_submit_button("💾 Guardar", type="primary")
        
        cursor.close()
        
        if guardar:
            if cant <= 0:
                st.warning("⚠️ La cantidad debe ser mayor a 0.")
            else:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha, unidad, nota) VALUES (%s, %s, '', '', %s, %s, %s, %s)", 
                    (mi_taller, prod, cant, datetime.now().isoformat(), unidad, nota)
                )
                conn.commit()
                cursor.close()
                st.success(f"✅ Material recibido: {cant} {label_u} de {prod}")
                st.balloons()
