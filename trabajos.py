# trabajos.py
import streamlit as st
from datetime import datetime
from utils import get_db
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

UNIDAD_LABEL = {"pza": "pza", "m": "m", "m2": "m²"}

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
    c.drawString(50, y, f"Precio total: ${trabajo.get('precio', 0):,.2f}"); y -= 18
    c.drawString(50, y, f"Anticipo: ${trabajo.get('anticipo', 0):,.2f}"); y -= 18
    c.drawString(50, y, f"Saldo pendiente: ${trabajo.get('precio', 0) - trabajo.get('anticipo', 0):,.2f}"); y -= 30

    if materiales:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, "MATERIAL A USAR"); y -= 20
        c.setFont("Helvetica", 10)
        c.drawString(50, y, "Producto")
        c.drawString(400, y, "Cant.")
        c.drawString(480, y, "Unidad")
        y -= 5
        c.line(50, y, 550, y)
        y -= 15
        for m in materiales:
            prod = str(m[0])[:45]
            cant = m[1]
            uni = UNIDAD_LABEL.get(m[2] if len(m) > 2 else "pza", "pza")
            c.drawString(50, y, prod)
            c.drawString(400, y, str(cant))
            c.drawString(480, y, uni)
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
    st.caption("Registra trabajos simples: cliente, descripción, fecha, precio, anticipo y material opcional.")

    conn = get_db()
    cursor = conn.cursor()

    # Obtener tipo_negocio del usuario actual
    cursor.execute("SELECT tipo_negocio FROM usuarios WHERE tenant_id = %s LIMIT 1", (mi_taller,))
    row_tipo = cursor.fetchone()
    tipo_negocio = row_tipo[0] if row_tipo and row_tipo[0] else "herreria"

    # Productos con stock > 0
    cursor.execute("""
        SELECT producto, SUM(cantidad) as disponible
        FROM recepciones
        WHERE tenant_id = %s
        GROUP BY producto
        HAVING SUM(cantidad) > 0
    """, (mi_taller,))
    productos_stock = cursor.fetchall()

    # Categorías (globales filtradas por tipo_negocio + propias)
    cursor.execute("""
        SELECT DISTINCT categoria FROM catalogo_productos 
        WHERE (tenant_id = %s OR (es_global = TRUE AND tipo_negocio = %s)) 
        AND categoria IS NOT NULL
        ORDER BY categoria
    """, (mi_taller, tipo_negocio))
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

    # Anticipo
    anticipo = st.number_input("Anticipo recibido ($)", min_value=0.0, value=0.0, step=50.0, key="trab_anticipo")
    saldo_pendiente = precio - anticipo
    st.info(f"💰 Saldo pendiente: **${saldo_pendiente:,.2f}** (Total: ${precio:,.2f} - Anticipo: ${anticipo:,.2f})")

    st.markdown("#### Material a
