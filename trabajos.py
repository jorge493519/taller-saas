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
    c.drawString(50, y, f"Mano de obra: ${trabajo.get('mano_obra', 0):,.2f}"); y -= 18
    mat_cli = "Si" if trabajo.get('material_cliente') else "No"
    c.drawString(50, y, f"Material del cliente: {mat_cli}"); y -= 30

    if materiales:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, "MATERIAL A USAR"); y -= 20
        c.setFont("Helvetica", 10)
        c.drawString(50, y, "Producto")
        c.drawString(350, y, "Lote")
        c.drawString(450, y, "Cant.")
        y -= 5
        c.line(50, y, 550, y)
        y -= 15
        for m in materiales:
            prod = str(m[0])[:40]
            lote = str(m[1])[:15]
            cant = m[2]
            c.drawString(50, y, prod)
            c.drawString(350, y, lote)
            c.drawString(450, y, str(cant))
            y -= 15
        y -= 10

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
    st.subheader("📝 Trabajos (Modo Oficio)")
    st.caption("Registra trabajos simples: cliente, descripción, material a usar y fecha de entrega.")

    conn = get_db()
    cursor = conn.cursor()

    # Traer productos con stock > 0
    cursor.execute("""
        SELECT producto, lote, batch_proveedor, SUM(cantidad) as disponible
        FROM recepciones
        WHERE tenant_id = %s
        GROUP BY producto, lote, batch_proveedor
        HAVING SUM(cantidad) > 0
    """, (mi_taller,))
    productos_stock = cursor.fetchall()

    # Clientes
    cursor.execute("SELECT nombre FROM catalogo_clientes WHERE tenant_id = %s ORDER BY nombre", (mi_taller,))
    clientes_db = cursor.fetchall()
    lista_clientes = ["Público en general"] + [c[0] for c in clientes_db] if clientes_db else ["Público en general"]

    # Inicializar materiales en session_state
    if "trabajo_materiales_temp" not in st.session_state:
        st.session_state["trabajo_materiales_temp"] = []

    st.markdown("### ➕ Nuevo trabajo")

    col1, col2 = st.columns(2)
    with col1:
        cliente = st.selectbox("Cliente", lista_clientes, key="trab_cliente")
        descripcion = st.text_input("¿Qué hay que hacer?", placeholder="Ej. 10 bastidores 1x1", key="trab_desc")
        cantidad = st.number_input("Cantidad", min_value=1, value=1, key="trab_cant")
    with col2:
        fecha_entrega = st.date_input("Fecha de entrega", key="trab_fecha")
        mano_obra = st.number_input("Mano de obra / servicio ($)", min_value=0.0, value=0.0, step=10.0, key="trab_mo")
        material_cliente = st.checkbox("¿Material del cliente?", key="trab_mat_cli")

    notas = st.text_area("Notas (opcional)", key="trab_notas")

    st.markdown("#### Material a usar (del inventario)")

    if not material_cliente:
        if productos_stock:
            opciones_prod = [f"{p[0]} (Lote: {p[1]} | Batch: {p[2]}) - Disp: {p[3]} pzas" for p in productos_stock]
            col_p, col_c, col_add = st.columns([4, 1, 1])
            with col_p:
                prod_sel = st.selectbox("Producto", opciones_prod, key="trab_prod_sel")
            with col_c:
                cant_mat = st.number_input("Cantidad", min_value=1, value=1, key="trab_cant_mat")
            with col_add:
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("➕ Agregar material", key="trab_btn_add_mat"):
                    import re
                    prod_nombre = prod_sel.rsplit(" (Lote:", 1)[0]
                    lote_match = re.search(r"Lote: (.*?) \|", prod_sel)
                    batch_match = re.search(r"Batch: (.*?)\)", prod_sel)
                    lote = lote_match.group(1) if lote_match else ""
                    batch = batch_match.group(1) if batch_match else ""
                    st.session_state["trabajo_materiales_temp"].append({
                        "producto": prod_nombre, "lote": lote, "batch": batch, "cantidad": cant_mat
                    })
                    st.rerun()
        else:
            st.warning("⚠️ No hay productos con stock. Ve a Recibir primero.")

        if st.session_state["trabajo_materiales_temp"]:
            st.dataframe(st.session_state["trabajo_materiales_temp"], use_container_width=True)
            if st.button("🗑️ Limpiar materiales", key="trab_btn_clear_mat"):
                st.session_state["trabajo_materiales_temp"] = []
                st.rerun()
    else:
        st.info("Material del cliente: no se descuenta del inventario.")

    if st.button("💾 Guardar trabajo", type="primary", key="trab_btn_save"):
        if not descripcion:
            st.error("❌ Escribe la descripción del trabajo.")
        else:
            cursor.execute("""
                INSERT INTO trabajos (tenant_id, cliente, descripcion, cantidad, fecha_entrega, material_cliente, mano_obra, notas, estatus)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Pendiente')
                RETURNING id
            """, (mi_taller, cliente, descripcion, cantidad, fecha_entrega.strftime("%Y-%m-%d"), material_cliente, mano_obra, notas))
            trabajo_id = cursor.fetchone()[0]

            if not material_cliente:
                for m in st.session_state["trabajo_materiales_temp"]:
                    cursor.execute("""
                        INSERT INTO trabajo_materiales (trabajo_id, producto, lote, batch, cantidad)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (trabajo_id, m["producto"], m["lote"], m["batch"], m["cantidad"]))
                    cursor.execute("""
                        INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (mi_taller, m["producto"], m["lote"], m["batch"], -m["cantidad"], datetime.now().isoformat()))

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
        st.markdown(f"**{icono} Trabajo #{tid}** - {cli} | {desc} ({cant} pzas) | Entrega: {f_ent} | {estatus}")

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
                conn.commit(); cur2.close(); st.rerun()
        with col_b4:
            if st.button("📄 PDF", key=f"pdf_{tid}"):
                cur2 = conn.cursor()
                cur2.execute("SELECT producto, lote, cantidad FROM trabajo_materiales WHERE trabajo_id = %s", (tid,))
                mats = cur2.fetchall()
                cur2.close()
                trabajo_dict = {
                    "id": tid, "cliente": cli, "descripcion": desc, "cantidad": cant,
                    "fecha_entrega": f_ent, "material_cliente": mat_cli, "mano_obra": mo,
                    "notas": notas, "creado_en": str(creado)
                }
                pdf = generar_pdf_trabajo(trabajo_dict, mats, mi_taller)
                st.download_button("📄 Descargar PDF", pdf, f"trabajo_{tid}.pdf", "application/pdf", key=f"dl_{tid}")
