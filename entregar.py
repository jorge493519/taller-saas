# entregar.py
import streamlit as st
import re
from datetime import datetime, timedelta
from utils import get_db, generar_pdf_resumen_factura

def mostrar(mi_taller, lista_clientes):
    st.subheader("📤 Salida de Producto Terminado")
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT producto, lote, batch_proveedor, SUM(cantidad) as disponible 
        FROM recepciones WHERE tenant_id = %s AND producto LIKE '%% + %%' 
        GROUP BY producto, lote, batch_proveedor HAVING SUM(cantidad) > 0
    """, (mi_taller,))
    lotes_pt = cursor.fetchall()
    
    if not lotes_pt:
        st.warning("⚠️ No hay producto terminado en inventario. Primero ve a 'Ensamble'.")
        cursor.close()
        return
    
    opciones_pt = [f"{p[0]} (Lote: {p[1]} | Batch: {p[2]}) - Disp: {p[3]} pzas" for p in lotes_pt]
    
    # Inicializar detalle en session_state
    if "detalle_lineas" not in st.session_state:
        st.session_state["detalle_lineas"] = []
    
    # ─── SECCIÓN DE DETALLE (FUERA DEL FORM) ───
    st.markdown("### Detalle de la venta (opcional)")
    col_c, col_cant, col_pu, col_add = st.columns([3, 1, 1, 1])
    with col_c: 
        concepto = st.text_input("Concepto", key="det_concepto")
    with col_cant: 
        cant_linea = st.number_input("Cantidad", min_value=1, value=1, key="det_cant")
    with col_pu: 
        pu_linea = st.number_input("Precio unitario", min_value=0.0, value=0.0, step=1.0, key="det_pu")
    with col_add:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("➕ Agregar línea", key="btn_add_linea"):
            if concepto:
                st.session_state["detalle_lineas"].append({
                    "concepto": concepto,
                    "cantidad": cant_linea,
                    "precio_unitario": pu_linea,
                    "subtotal": cant_linea * pu_linea
                })
                st.rerun()
    
    if st.session_state["detalle_lineas"]:
        st.dataframe(st.session_state["detalle_lineas"], use_container_width=True)
        total_detalle = sum(l["subtotal"] for l in st.session_state["detalle_lineas"])
        st.markdown(f"**Total del detalle: ${total_detalle:,.2f}**")
        if st.button("🗑️ Limpiar detalle", key="btn_clear_detalle"):
            st.session_state["detalle_lineas"] = []
            st.rerun()
    
    st.divider()
    
    # ─── FORMULARIO DE ENTREGA ───
    with st.form("form_entregar"):
        producto_seleccionado = st.selectbox("Selecciona el producto a entregar", opciones_pt)
        cliente_entrega = st.selectbox("Cliente que recibe", lista_clientes)
        cant_ent = st.number_input("Cantidad a entregar", min_value=1, value=1)
        folio_real = st.text_input("Folio de Factura Real (Ej. 1218)", placeholder="Escribe tu folio real")
        
        buscar = st.form_submit_button("🔍 Verificar y Entregar", type="primary")

    if buscar and producto_seleccionado:
        if not folio_real:
            st.error("❌ Por favor, escribe el folio real de la factura.")
        else:
            # CORRECCIÓN: usar rsplit para no perder "(Para ...)"
            prod_ent = producto_seleccionado.rsplit(" (Lote:", 1)[0]
            lote_ent = re.search(r"Lote: (.*?) \|", producto_seleccionado).group(1)
            batch_ent = re.search(r"Batch: (.*?)\)", producto_seleccionado).group(1)
            
            cursor.execute("SELECT SUM(cantidad) FROM recepciones WHERE tenant_id = %s AND producto = %s AND lote = %s", (mi_taller, prod_ent, lote_ent))
            stock_actual = cursor.fetchone()[0] or 0
            
            if stock_actual < cant_ent:
                st.error(f"❌ Stock insuficiente. Disponible: {stock_actual} pzas.")
            else:
                cursor.execute("INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha) VALUES (%s,%s,%s,%s,%s,%s)", (mi_taller, prod_ent, lote_ent, batch_ent, -cant_ent, datetime.now().isoformat()))
                
                if st.session_state["detalle_lineas"]:
                    total_factura = sum(l["subtotal"] for l in st.session_state["detalle_lineas"])
                else:
                    total_factura = 0.0
                
                hoy = datetime.now(); fecha_venc = hoy + timedelta(days=40)
                
                cursor.execute("INSERT INTO facturas (tenant_id, cliente, monto, fecha_emision, fecha_pago, fecha_pago_real, estado, folio_real) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id", (mi_taller, cliente_entrega, total_factura, hoy.strftime("%Y-%m-%d"), fecha_venc.strftime("%Y-%m-%d"), None, "En Tránsito (Pendiente de Calidad)", folio_real))
                factura_id = cursor.fetchone()[0]
                
                for linea in st.session_state["detalle_lineas"]:
                    cursor.execute("INSERT INTO detalle_facturas (tenant_id, factura_id, concepto, cantidad, precio_unitario, subtotal) VALUES (%s,%s,%s,%s,%s,%s)", (mi_taller, factura_id, linea["concepto"], linea["cantidad"], linea["precio_unitario"], linea["subtotal"]))
                
                conn.commit()
                cursor.close()
                
                st.success(f"✅ Entrega registrada con Folio {folio_real}: {cant_ent} pzas de {prod_ent}.")
                st.info(f"💵 Factura generada por **${total_factura:,.2f}**. Estado: En Tránsito.")
                
                # PDF con detalle (ANTES de limpiar el detalle)
                pdf_resumen = generar_pdf_resumen_factura(
                    cliente_entrega, prod_ent, lote_ent, batch_ent, cant_ent, 0, total_factura,
                    lineas_detalle=st.session_state["detalle_lineas"]
                )
                st.download_button("📄 Descargar Resumen para Red 2000", pdf_resumen, f"resumen_{lote_ent}.pdf", "application/pdf")
                st.balloons()
                
                # Limpiar detalle DESPUÉS de generar el PDF
                st.session_state["detalle_lineas"] = []