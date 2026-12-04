# entregar.py
import streamlit as st
import re
from datetime import datetime, timedelta
from utils import get_db, generar_pdf_resumen_factura

def mostrar(mi_taller, lista_clientes):
    st.subheader("📤 Salida de Producto Terminado")
    conn = get_db()
    cursor = conn.cursor()
    
    with st.form("form_entregar"):
        cursor.execute("""
            SELECT producto, lote, batch_proveedor, SUM(cantidad) as disponible 
            FROM recepciones WHERE tenant_id = %s AND producto LIKE '%% + %%' 
            GROUP BY producto, lote, batch_proveedor HAVING SUM(cantidad) > 0
        """, (mi_taller,))
        lotes_pt = cursor.fetchall()
        
        if not lotes_pt:
            st.warning("⚠️ No hay producto terminado en inventario. Primero ve a 'Ensamble'.")
            producto_seleccionado = None; cant_ent = 1; precio_unitario = 0.0; folio_real = ""; cliente_entrega = ""
            buscar = st.form_submit_button("🔍 Verificar y Entregar", type="primary")
        else:
            opciones_pt = [f"{p[0]} (Lote: {p[1]} | Batch: {p[2]}) - Disp: {p[3]} pzas" for p in lotes_pt]
            producto_seleccionado = st.selectbox("Selecciona el producto a entregar", opciones_pt)
            
            cliente_entrega = st.selectbox("Cliente que recibe", lista_clientes)
            
            precio_unitario = st.number_input("Precio por pieza ($)", min_value=0.0, value=10.0, step=1.0)
            cant_ent = st.number_input("Cantidad a entregar", min_value=1, value=1)
            folio_real = st.text_input("Folio de Factura Real (Ej. 1218)", placeholder="Escribe tu folio real")
            
            buscar = st.form_submit_button("🔍 Verificar y Entregar", type="primary")

    if buscar and producto_seleccionado:
        if not folio_real:
            st.error("❌ Por favor, escribe el folio real de la factura.")
        else:
            prod_ent = producto_seleccionado.split(" (")[0]
            lote_ent = re.search(r"Lote: (.*?) \|", producto_seleccionado).group(1)
            batch_ent = re.search(r"Batch: (.*?)\)", producto_seleccionado).group(1)
            
            cursor.execute("SELECT SUM(cantidad) FROM recepciones WHERE tenant_id = %s AND lote = %s", (mi_taller, lote_ent))
            stock_actual = cursor.fetchone()[0] or 0
            
            if stock_actual < cant_ent:
                st.error(f"❌ Stock insuficiente. Disponible: {stock_actual} pzas.")
            else:
                cursor.execute("INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha) VALUES (%s,%s,%s,%s,%s,%s)", (mi_taller, prod_ent, lote_ent, batch_ent, -cant_ent, datetime.now().isoformat()))
                total_factura = cant_ent * precio_unitario
                hoy = datetime.now(); fecha_venc = hoy + timedelta(days=40)
                
                cursor.execute("INSERT INTO facturas (tenant_id, cliente, monto, fecha_emision, fecha_pago, fecha_pago_real, estado, folio_real) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", (mi_taller, cliente_entrega, total_factura, hoy.strftime("%Y-%m-%d"), fecha_venc.strftime("%Y-%m-%d"), None, "En Tránsito (Pendiente de Calidad)", folio_real))
                
                conn.commit()
                cursor.close()
                
                st.success(f"✅ Entrega registrada con Folio {folio_real}: {cant_ent} pzas de {prod_ent}.")
                st.info(f"💵 Factura generada por **${total_factura:,.2f}**. Estado: En Tránsito.")
                
                pdf_resumen = generar_pdf_resumen_factura(cliente_entrega, prod_ent, lote_ent, batch_ent, cant_ent, precio_unitario, total_factura)
                st.download_button("📄 Descargar Resumen para Red 2000", pdf_resumen, f"resumen_{lote_ent}.pdf", "application/pdf")
                st.balloons()