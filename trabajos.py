# trabajos.py
import streamlit as st
from datetime import datetime
from utils import get_db
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter


def generar_pdf_trabajo(trabajo, materiales, nombre_taller):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, height - 60, "HOJA DE TRABAJO")
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 80, f"Taller: {nombre_taller}")
    c.drawString(50, height - 95, f"Trabajo ID: {trabajo['id']}")
    c.drawString(350, height - 95, f"Fecha: {trabajo.get('creado_en', '')[:10]}")

    c.line(50, height - 110, width - 50, height - 110)

    y = height - 140
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "DATOS DEL TRABAJO"); y -= 20
    c.setFont("Helvetica", 11)
    c.drawString(50, y, f"Cliente: {trabajo.get('cliente', '')}"); y -= 18
    c.drawString(50, y, f"Descripcion: {trabajo.get('descripcion', '')}"); y -= 18
    c.drawString(50, y, f"Cantidad: {trabajo.get('cantidad', 1)}"); y -= 18
    c.drawString(50, y, f"Fecha entrega: {trabajo.get('fecha_entrega', '')}"); y -= 18
    c.drawString(50, y, f"Precio: ${trabajo.get('precio', 0):,.2f}"); y -= 30

    if materiales:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, "MATERIAL A USAR"); y -= 20
        c.setFont("Helvetica", 10)
        c.drawString(50, y, "Producto")
        c.drawString(450, y, "Cant.")
        y -= 5
        c.line(50, y, 550, y)
        y -= 15
        for m in materiales:
            prod = str(m[0])[:50]
            cant = m[1]
            c.drawString(50, y, prod)
            c.drawString(450, y, str(cant))
            y -= 15
        y -= 10
    else:
        c.setFont("Helvetica", 10)
        c.drawString(50, y, "Sin material asignado"); y -= 15

    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "NOTAS:"); y -= 20
    c.setFont("Helvetica", 10)
    notas = trabajo.get('notas') or ''
    if notas:
        for i in range(0, len(notas), 80):
            c.drawString(50, y, notas[i:i+80]); y -= 15
    else:
        c.drawString(50, y, "____________________________________________________________"); y -= 18
    y -= 20

    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "RECIBIO (Operario)"); c.drawString(320, y, "ENTREGO (Supervisor)"); y -= 20
    c.setFont("Helvetica", 11)
    c.drawString(50, y, "Nombre: ____________________"); c.drawString(320, y, "Nombre: ____________________"); y -= 25
    c.drawString(50, y, "Firma: _____________________"); c.drawString(320, y, "Firma: _____________________"); y -= 25
    c.drawString(50, y, "Fecha: _____________________"); c.drawString(320, y, "Fecha: _____________________")

    c.save()
    buffer.seek(0)
    return buffer


def mostrar(mi_taller):
    st.subheader("📝 Trabajos")
    st.caption("Registra trabajos simples: cliente, descripción, fecha, precio y material opcional.")

    conn = get_db()
    cursor = conn.cursor()

    # Productos con stock > 0
    cursor.execute("""
        SELECT producto, SUM(cantidad) as disponible
        FROM recepciones
        WHERE tenant_id = %s
        GROUP BY producto
        HAVING SUM(cantidad) > 0
    """, (mi_taller,))
    productos_stock = cursor.fetchall()

    # Categorías
    cursor.execute("""
        SELECT DISTINCT categoria FROM catalogo_productos 
        WHERE (tenant_id = %s OR es_global = TRUE) AND categoria IS NOT NULL
        ORDER BY categoria
    """, (mi_taller,))
    categorias = [c[0] for c in cursor.fetchall()]

    # Clientes
    cursor.execute("SELECT nombre FROM catalogo_clientes WHERE tenant_id = %s ORDER BY nombre", (mi_taller,))
    clientes_db = cursor.fetchall()
    lista_clientes = ["Público en general"] + [c[0] for c in clientes_db] if clientes_db else ["Público en general"]

    if "trabajo_materiales_temp" not in st.session_state:
        st.session_state["trabajo_materiales_temp"] = []

    st.markdown("### ➕ Nuevo trabajo")

    col1, col2 = st.columns(2)
    with col1:
        cliente = st.selectbox("Cliente", lista_clientes, key="trab_cliente")
        descripcion = st.text_input("¿Qué hay que hacer?", placeholder="Ej. Puerta clásica 1x2.10", key="trab_desc")
    with col2:
        fecha_entrega = st.date_input("¿Para cuándo?", key="trab_fecha")
        precio = st.number_input("¿Cuánto cobras? ($)", min_value=0.0, value=0.0, step=50.0, key="trab_precio")

    st.markdown("#### Material a usar (opcional)")
    if categorias:
        categoria_sel = st.selectbox("Categoría", categorias, key="trab_cat")
        
        # Traer TODOS los productos de esa categoría (con o sin stock)
        cursor.execute("""
            SELECT nombre FROM catalogo_productos 
            WHERE (tenant_id = %s OR es_global = TRUE) 
            AND categoria = %s
            ORDER BY nombre
        """, (mi_taller, categoria_sel))
        prods_cat = [p[0] for p in cursor.fetchall()]
        
        if prods_cat:
            # Stock actual por producto
            stock_dict = {p[0]: p[1] for p in productos_stock}
            
            opciones_prod = []
            for p in prods_cat:
                disp = stock_dict.get(p, 0)
                if disp > 0:
                    opciones_prod.append(f"{p} - Disp: {disp} pzas")
                else:
                    opciones_prod.append(f"{p} - Sin stock")
            
            col_p, col_c, col_add = st.columns([4, 1, 1])
            with col_p:
                prod_sel = st.selectbox("Producto", opciones_prod, key="trab_prod_sel")
            with col_c:
                cant_mat = st.number_input("Cantidad", min_value=1, value=1, key="trab_cant_mat")
            with col_add:
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("➕ Agregar", key="trab_btn_add_mat"):
                    prod_nombre = prod_sel.rsplit(" - ", 1)[0]
                    st.session_state["trabajo_materiales_temp"].append({
                        "producto": prod_nombre, "cantidad": cant_mat
                    })
                    st.rerun()
            
            if "Sin stock" in prod_sel:
                st.warning("⚠️ Este producto no tiene stock. Se agregará al trabajo pero el inventario quedará en negativo.")
        else:
            st.info("No hay productos en esa categoría.")
    else:
        st.info("No hay categorías configuradas.")

    if st.session_state["trabajo_materiales_temp"]:
        st.markdown("**Materiales agregados:**")
        st.dataframe(st.session_state["trabajo_materiales_temp"], use_container_width=True)
        if st.button("🗑️ Limpiar material", key="trab_btn_clear_mat"):
            st.session_state["trabajo_materiales_temp"] = []
            st.rerun()

    notas = st.text_area("Notas (opcional)", key="trab_notas")

    if st.button("💾 Guardar trabajo", type="primary", key="trab_btn_save"):
        if not descripcion:
            st.error("❌ Escribe la descripción del trabajo.")
        else:
            cursor.execute("""
                INSERT INTO trabajos (tenant_id, cliente, descripcion, cantidad, fecha_entrega, material_cliente, mano_obra, notas, estatus)
                VALUES (%s, %s, %s, 1, %s, FALSE, %s, %s, 'Pendiente')
                RETURNING id
            """, (mi_taller, cliente, descripcion, fecha_entrega.strftime("%Y-%m-%d"), precio, notas))
            trabajo_id = cursor.fetchone()[0]

            for m in st.session_state["trabajo_materiales_temp"]:
                cursor.execute("""
                    INSERT INTO trabajo_materiales (trabajo_id, producto, lote, batch, cantidad)
                    VALUES (%s, %s, '', '', %s)
                """, (trabajo_id, m["producto"], m["cantidad"]))
                cursor.execute("""
                    INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha)
                    VALUES (%s, %s, '', '', %s, %s)
                """, (mi_taller, m["producto"], -m["cantidad"], datetime.now().isoformat()))

            conn.commit()
            st.session_state["trabajo_materiales_temp"] = []
            st.success(f"✅ Trabajo guardado (ID {trabajo_id}).")
            st.rerun()

    st.divider()
    st.markdown("### 📋 Trabajos registrados")

    cursor.execute("""
        SELECT id, cliente, descripcion, cantidad, fecha_entrega, material_cliente, mano_obra, notas, estatus, creado_en
        FROM trabajos WHERE tenant_id = %s ORDER BY id DESC
    """, (mi_taller,))
    trabajos = cursor.fetchall()
    cursor.close()

    if not trabajos:
        st.info("No hay trabajos registrados.")
        return

    for t in trabajos:
        tid, cli, desc, cant, f_ent, mat_cli, mo, notas, estatus, creado = t
        icono = "🟡" if estatus == "Pendiente" else ("🔵" if estatus == "En proceso" else ("🟢" if estatus == "Terminado" else "📤"))
        st.markdown(f"**{icono} Trabajo #{tid}** - {cli} | {desc} | Entrega: {f_ent} | ${mo:,.2f} | {estatus}")

        col_b1, col_b2, col_b3, col_b4 = st.columns(4)
        with col_b1:
            if estatus == "Pendiente" and st.button("▶️ Empezar", key=f"ini_{tid}"):
                cur2 = conn.cursor()
                cur2.execute("UPDATE trabajos SET estatus = 'En proceso' WHERE id = %s", (tid,))
                conn.commit(); cur2.close(); st.rerun()
        with col_b2:
            if estatus == "En proceso" and st.button("✅ Terminar", key=f"fin_{tid}"):
                cur2 = conn.cursor()
                cur2.execute("UPDATE trabajos SET estatus = 'Terminado' WHERE id = %s", (tid,))
                conn.commit(); cur2.close(); st.rerun()
        with col_b3:
            if estatus == "Terminado" and st.button("📤 Entregar", key=f"ent_{tid}"):
                cur2 = conn.cursor()
                cur2.execute("UPDATE trabajos SET estatus = 'Entregado' WHERE id = %s", (tid,))
                
                # Crear factura automática (En Tránsito)
                hoy = datetime.now()
                cur2.execute("""
                    INSERT INTO facturas (tenant_id, cliente, monto, fecha_emision, fecha_pago, fecha_pago_real, estado, folio_real)
                    VALUES (%s, %s, %s, %s, %s, NULL, 'En Tránsito (Pendiente de Calidad)', %s)
                    RETURNING id
                """, (mi_taller, cli, mo, hoy.strftime("%Y-%m-%d"), hoy.strftime("%Y-%m-%d"), f"TRAB-{tid}"))
                factura_id = cur2.fetchone()[0]
                
                # Detalle de la factura
                cur2.execute("""
                    INSERT INTO detalle_facturas (tenant_id, factura_id, concepto, cantidad, precio_unitario, subtotal)
                    VALUES (%s, %s, %s, 1, %s, %s)
                """, (mi_taller, factura_id, desc, mo, mo))
                
                conn.commit()
                cur2.close()
                st.success(f"✅ Trabajo entregado y factura TRAB-{tid} creada (En Tránsito).")
                st.rerun()
        with col_b4:
            if st.button("📄 PDF", key=f"pdf_{tid}"):
                cur2 = conn.cursor()
                cur2.execute("SELECT producto, cantidad FROM trabajo_materiales WHERE trabajo_id = %s", (tid,))
                mats = cur2.fetchall()
                cur2.close()
                trabajo_dict = {
                    "id": tid, "cliente": cli, "descripcion": desc, "cantidad": cant,
                    "fecha_entrega": f_ent, "precio": mo,
                    "notas": notas, "creado_en": str(creado)
                }
                pdf = generar_pdf_trabajo(trabajo_dict, mats, mi_taller)
                st.download_button("📄 Descargar PDF", pdf, f"trabajo_{tid}.pdf", "application/pdf", key=f"dl_{tid}")
