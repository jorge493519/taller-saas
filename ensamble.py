# ensamble.py
import streamlit as st
import re
from datetime import datetime
from utils import get_db, generar_pdf_etiqueta_pt

def mostrar(mi_taller, lista_clientes):
    st.subheader("🛠️ Ensamble de Producto")
    cliente_ensamble = st.selectbox("¿Para qué cliente vas a ensamblar?", lista_clientes, key="cliente_ensamble")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT producto, lote, batch_proveedor, SUM(cantidad) as disponible 
        FROM recepciones 
        WHERE tenant_id = %s 
        GROUP BY producto, lote, batch_proveedor 
        HAVING SUM(cantidad) > 0
    """, (mi_taller,))
    lotes_disponibles = cursor.fetchall()
    cursor.close()
    
    if not lotes_disponibles:
        st.warning("⚠️ No hay materia prima en inventario. Primero ve a 'Recibir'.")
    else:
        todas_las_opciones = [f"{l[0]} (Lote: {l[1]} | Batch: {l[2]}) - Disp: {l[3]} pzas" for l in lotes_disponibles if "+" not in l[0]]
        
        if not todas_las_opciones:
            st.warning("⚠️ No hay productos disponibles para ensamblar.")
        else:
            with st.form("form_ensamble"):
                col_base, col_comp = st.columns(2)
                with col_base: 
                    base_seleccionada = st.selectbox("Selecciona el Producto BASE", todas_las_opciones)
                with col_comp: 
                    comp_seleccionado = st.selectbox("Selecciona el Producto COMPLEMENTO", todas_las_opciones)
                
                cant_armar = st.number_input("¿Cuántos ensambles vas a armar?", min_value=1, value=1)
                lote_pt = st.text_input("Lote del Producto Terminado", placeholder="Ej. 20261116")
                armar = st.form_submit_button("🛠️ Realizar Ensamble", type="primary")

            if armar and lote_pt:
                if base_seleccionada == comp_seleccionado:
                    st.error("❌ El producto BASE y el COMPLEMENTO no pueden ser el mismo.")
                else:
                    b_prod = base_seleccionada.split(" (")[0]
                    b_lote = re.search(r"Lote: (.*?) \|", base_seleccionada).group(1)
                    b_batch = re.search(r"Batch: (.*?)\)", base_seleccionada).group(1)
                    
                    c_prod = comp_seleccionado.split(" (")[0]
                    c_lote = re.search(r"Lote: (.*?) \|", comp_seleccionado).group(1)
                    c_batch = re.search(r"Batch: (.*?)\)", comp_seleccionado).group(1)
                    
                    cursor = conn.cursor()
                    cursor.execute("SELECT SUM(cantidad) FROM recepciones WHERE tenant_id = %s AND producto = %s AND lote = %s", (mi_taller, b_prod, b_lote))
                    stock_b = cursor.fetchone()[0] or 0
                    cursor.execute("SELECT SUM(cantidad) FROM recepciones WHERE tenant_id = %s AND producto = %s AND lote = %s", (mi_taller, c_prod, c_lote))
                    stock_c = cursor.fetchone()[0] or 0
                    
                    if stock_b < cant_armar or stock_c < cant_armar:
                        st.error(f"❌ Materia prima insuficiente. Base: {stock_b}, Complemento: {stock_c}.")
                    else:
                        cursor.execute("INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha) VALUES (%s,%s,%s,%s,%s,%s)", (mi_taller, b_prod, b_lote, b_batch, -cant_armar, datetime.now().isoformat()))
                        cursor.execute("INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha) VALUES (%s,%s,%s,%s,%s,%s)", (mi_taller, c_prod, c_lote, c_batch, -cant_armar, datetime.now().isoformat()))
                        
                        nombre_pt = f"{b_prod} + {c_prod} (Para {cliente_ensamble})"
                        batch_heredado = f"{b_batch} / {c_batch}"
                        cursor.execute("INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha) VALUES (%s,%s,%s,%s,%s,%s)", (mi_taller, nombre_pt, lote_pt, batch_heredado, cant_armar, datetime.now().isoformat()))
                        conn.commit()
                        cursor.close()
                        
                        st.success(f"✅ Ensamble completado para {cliente_ensamble}"); st.balloons()
                        
                        pdf_etiqueta = generar_pdf_etiqueta_pt(nombre_pt, lote_pt, b_batch, c_batch, b_prod, c_prod, cant_armar, cliente_ensamble)
                        st.download_button("🖨️ Descargar Etiqueta PDF", pdf_etiqueta, f"etiqueta_{lote_pt}.pdf", "application/pdf")