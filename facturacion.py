# facturacion.py
import streamlit as st
from datetime import datetime
from utils import get_db, generar_pdf_resumen_factura

def mostrar(mi_taller):
    st.subheader("💵 Facturación y Cobranza")
    
    tab_facturas, tab_venta_directa = st.tabs(["📋 Facturas", "🛒 Venta Directa"])
    
    with tab_facturas:
        _mostrar_facturas(mi_taller)
    
    with tab_venta_directa:
        _mostrar_venta_directa(mi_taller)


def _mostrar_facturas(mi_taller):
    st.markdown("### Facturas del taller")
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, folio_real, cliente, monto, fecha_emision, fecha_pago, fecha_pago_real, estado FROM facturas WHERE tenant_id = %s ORDER BY id DESC", (mi_taller,))
    facturas = cursor.fetchall()
    cursor.close()
    
    if facturas:
        lista_facturas = [{"Folio": f[1] if f[1] else f[0], "Cliente": f[2], "Monto": f"${f[3]:,.2f}", "Emisión": f[4], "Vencimiento": f[5], "Fecha Pago Real": f[6] if f[6] else "-", "Estado": "🟡 En Tránsito" if f[7] == "En Tránsito (Pendiente de Calidad)" else ("🟢 Aprobado" if f[7] == "Aprobado por Calidad" else "🔵 Pagada")} for f in facturas]
        st.dataframe(lista_facturas, use_container_width=True, hide_index=True)
        st.divider()
    
    st.markdown("### Actualizar Factura")
    with st.form("form_actualizar_factura"):
        if not facturas:
            st.info("No hay facturas para actualizar.")
        else:
            opciones = [(f[0], f[1] or str(f[0]), f[2]) for f in facturas]
            labels = [f"Folio {folio} - {cli}" for _, folio, cli in opciones]
            sel = st.selectbox("Selecciona la factura a actualizar", labels)
            id_factura = opciones[labels.index(sel)][0]
            
            col_estado, col_fecha = st.columns(2)
            with col_estado: nuevo_estado = st.selectbox("Cambiar Estado", ["Aprobado por Calidad", "Pagada"])
            with col_fecha: fecha_real = st.date_input("Fecha real de pago", value=datetime.now())
            
            actualizar = st.form_submit_button("✅ Actualizar Factura")
            
            if actualizar:
                cursor = conn.cursor()
                if nuevo_estado == "Pagada":
                    cursor.execute("UPDATE facturas SET estado = %s, fecha_pago_real = %s WHERE id = %s AND tenant_id = %s", (nuevo_estado, fecha_real.strftime("%Y-%m-%d"), id_factura, mi_taller))
                else:
                    cursor.execute("UPDATE facturas SET estado = %s WHERE id = %s AND tenant_id = %s", (nuevo_estado, id_factura, mi_taller))
                conn.commit()
                cursor.close()
                st.success("✅ Factura actualizada."); st.rerun()

    st.divider()
    st.markdown("### Detalle de facturas")
    if facturas:
        opciones_det = [(f[0], f[1] or str(f[0]), f[2]) for f in facturas]
        labels_det = [f"Folio {folio} - {cli}" for _, folio, cli in opciones_det]
        sel_det = st.selectbox("Selecciona una factura para ver su detalle", labels_det, key="sel_detalle")
        id_det = opciones_det[labels_det.index(sel_det)][0]
        cursor = conn.cursor()
        cursor.execute("SELECT concepto, cantidad, precio_unitario, subtotal FROM detalle_facturas WHERE tenant_id = %s AND factura_id = %s ORDER BY id", (mi_taller, id_det))
        lineas = cursor.fetchall()
        cursor.close()
        if lineas:
            st.dataframe(
                [{"Concepto": l[0], "Cantidad": l[1], "Precio Unitario": f"${l[2]:,.2f}", "Subtotal": f"${l[3]:,.2f}"} for l in lineas],
                use_container_width=True, hide_index=True
            )
            total_det = sum(l[3] for l in lineas)
            st.markdown(f"**Total: ${total_det:,.2f}**")
        else:
            st.info("Esta factura no tiene detalle de ventas.")
    else:
        st.info("No hay facturas registradas.")


def _mostrar_venta_directa(mi_taller):
    st.markdown("### 🛒 Venta Directa (Mostrador)")
    st.caption("Vende producto con stock disponible sin pasar por ensamble. La factura se registra como **Pagada**.")
    
    conn = get_db()
    cursor = conn.cursor()
    
    # 1. Productos con stock > 0 (MP y PT)
    cursor.execute("""
        SELECT producto, lote, batch_proveedor, SUM(cantidad) as disponible
        FROM recepciones
        WHERE tenant_id = %s
        GROUP BY producto, lote, batch_proveedor
        HAVING SUM(cantidad) > 0
    """, (mi_taller,))
    productos_stock = cursor.fetchall()
    
    if not productos_stock:
        st.warning("⚠️ No hay productos con stock disponible. Primero ve a 'Recibir' o 'Ensamble'.")
        cursor.close()
        return
    
    # 2. Clientes del catálogo + "Público en general"
    cursor.execute("SELECT nombre FROM catalogo_clientes WHERE tenant_id = %s ORDER BY nombre", (mi_taller,))
    clientes_db = cursor.fetchall()
    cursor.close()
    
    lista_clientes = ["Público en general"] + [c[0] for c in clientes_db]
    
    # Opciones de producto con etiqueta de PT/MP
    opciones_producto = []
    for p in productos_stock:
        es_pt = "+" in p[0]
        etiqueta = "🟢 PT" if es_pt else "🔵 MP"
        opciones_producto.append(f"{etiqueta} | {p[0]} (Lote: {p[1]} | Batch: {p[2]}) - Disp: {p[3]} pzas")
    
    with st.form("form_venta_directa", clear_on_submit=True):
        col_prod, col_cli = st.columns(2)
        with col_prod:
            prod_sel = st.selectbox("Producto a vender", opciones_producto, key="vd_prod")
        with col_cli:
            cli_sel = st.selectbox("Cliente", lista_clientes, key="vd_cli")
        
        col_cant, col_pu = st.columns(2)
        with col_cant:
            cant_vd = st.number_input("Cantidad", min_value=1, value=1, key="vd_cant")
        with col_pu:
            pu_vd = st.number_input("Precio unitario", min_value=0.0, value=0.0, step=1.0, key="vd_pu")
        
        folio_vd = st.text_input("Folio de factura real (opcional)", placeholder="Ej. 1218. Si lo dejas vacío, se genera automático", key="vd_folio")
        
        vender = st.form_submit_button("💵 Registrar Venta Directa", type="primary")
    
    if vender:
        if pu_vd <= 0:
            st.error("❌ El precio unitario debe ser mayor a 0.")
            return
        
        # Parsear producto seleccionado
        prod_limpio = prod_sel.split(" | ", 1)[1]  # quitar "🟢 PT | "
        prod_nombre = prod_limpio.rsplit(" (Lote:", 1)[0]
        
        import re
        lote_match = re.search(r"Lote: (.*?) \|", prod_sel)
        batch_match = re.search(r"Batch: (.*?)\)", prod_sel)
        lote_vd = lote_match.group(1) if lote_match else ""
        batch_vd = batch_match.group(1) if batch_match else ""
        
        cursor = conn.cursor()
        
        # Validar stock
        cursor.execute("""
            SELECT SUM(cantidad) FROM recepciones
            WHERE tenant_id = %s AND producto = %s AND lote = %s
        """, (mi_taller, prod_nombre, lote_vd))
        stock_actual = cursor.fetchone()[0] or 0
        
        if stock_actual < cant_vd:
            cursor.close()
            st.error(f"❌ Stock insuficiente. Disponible: {stock_actual} pzas.")
            return
        
        # Folio automático si está vacío
        folio_final = folio_vd.strip() if folio_vd.strip() else f"VD-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        
        # 1. Descontar inventario
        cursor.execute("""
            INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (mi_taller, prod_nombre, lote_vd, batch_vd, -cant_vd, datetime.now().isoformat()))
        
        # 2. Calcular monto
        subtotal_vd = cant_vd * pu_vd
        total_vd = subtotal_vd  # (IVA se agrega en Paso 2)
        
        # 3. Insertar factura como Pagada
        hoy = datetime.now()
        cursor.execute("""
            INSERT INTO facturas (tenant_id, cliente, monto, fecha_emision, fecha_pago, fecha_pago_real, estado, folio_real)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (mi_taller, cli_sel, total_vd, hoy.strftime("%Y-%m-%d"), hoy.strftime("%Y-%m-%d"), hoy.strftime("%Y-%m-%d"), "Pagada", folio_final))
        factura_id = cursor.fetchone()[0]
        
        # 4. Insertar detalle (una línea)
        cursor.execute("""
            INSERT INTO detalle_facturas (tenant_id, factura_id, concepto, cantidad, precio_unitario, subtotal)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (mi_taller, factura_id, prod_nombre, cant_vd, pu_vd, subtotal_vd))
        
        conn.commit()
        cursor.close()
        
        st.success(f"✅ Venta directa registrada. Folio: **{folio_final}**")
        st.info(f"💵 Total: **${total_vd:,.2f}** | Cliente: {cli_sel} | {cant_vd} pzas de {prod_nombre}")
        st.balloons()
        
        # 5. PDF
        pdf = generar_pdf_resumen_factura(
            cli_sel, prod_nombre, lote_vd, batch_vd, cant_vd, pu_vd, total_vd,
            lineas_detalle=[{
                "concepto": prod_nombre,
                "cantidad": cant_vd,
                "precio_unitario": pu_vd,
                "subtotal": subtotal_vd
            }]
        )
        st.download_button(
            "📄 Descargar Resumen de Venta Directa",
            pdf,
            f"venta_directa_{folio_final}.pdf",
            "application/pdf"
        )