# utils.py
import psycopg2
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from barcode import Code128
from barcode.writer import ImageWriter
from datetime import datetime

import streamlit as st

# Cadena de conexión al Shared Pooler de Supabase (IPv4, compatible con Streamlit Cloud)
DATABASE_URL = "postgresql://postgres.werfcoacqzyxdrjzwhng:PMn97VA6thuqj1Vp@aws-0-us-east-2.pooler.supabase.com:5432/postgres"

@st.cache_resource
def _crear_conexion():
    """Crea una conexión PostgreSQL (cacheada)."""
    return psycopg2.connect(DATABASE_URL, sslmode='require')

def get_db():
    """Devuelve la conexión cacheada. Si se cerró, reconecta."""
    conn = _crear_conexion()
    try:
        if conn.closed != 0:
            _crear_conexion.clear()
            conn = _crear_conexion()
        else:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
    except Exception:
        try:
            conn.close()
        except Exception:
            pass
        _crear_conexion.clear()
        conn = _crear_conexion()
    return conn

def generar_pdf_etiqueta_pt(producto, lote, b_batch, c_batch, b_nombre, c_nombre, cantidad, cliente):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    
    # --- ETIQUETA 1 ---
    c.setFont("Helvetica-Bold", 14); c.drawString(50, 700, f"Producto: {producto[:60]}")
    c.setFont("Helvetica", 12); c.drawString(50, 680, f"Lote: {lote}")
    c.drawString(50, 665, f"Batch {b_nombre}: {b_batch}")
    c.drawString(50, 650, f"Batch {c_nombre}: {c_batch}")
    c.drawString(50, 635, f"Cantidad: {cantidad} pzas")
    c.drawString(50, 620, f"Cliente: {cliente}")
    
    codigo_texto = f"GC|PT|{lote}|{cantidad}"
    mi_codigo = Code128(codigo_texto, writer=ImageWriter())
    buffer_codigo = io.BytesIO(); mi_codigo.write(buffer_codigo); buffer_codigo.seek(0)
    img = ImageReader(buffer_codigo); c.drawImage(img, 50, 520, width=250, height=80)
    
    # --- ETIQUETA 2 ---
    c.setFont("Helvetica-Bold", 14); c.drawString(50, 350, f"Producto: {producto[:60]}")
    c.setFont("Helvetica", 12); c.drawString(50, 330, f"Lote: {lote}")
    c.drawString(50, 315, f"Batch {b_nombre}: {b_batch}")
    c.drawString(50, 300, f"Batch {c_nombre}: {c_batch}")
    c.drawString(50, 285, f"Cantidad: {cantidad} pzas")
    c.drawString(50, 270, f"Cliente: {cliente}")
    
    mi_codigo2 = Code128(codigo_texto, writer=ImageWriter())
    buffer_codigo2 = io.BytesIO(); mi_codigo2.write(buffer_codigo2); buffer_codigo2.seek(0)
    img2 = ImageReader(buffer_codigo2); c.drawImage(img2, 50, 170, width=250, height=80)
    
    c.setStrokeColorRGB(0.8, 0.8, 0.8)
    c.line(50, 440, 550, 440)
    
    c.save(); buffer.seek(0); return buffer

def generar_pdf_resumen_factura(cliente, producto, lote, batch, cantidad, precio_unitario, total, lineas_detalle=None):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Encabezado
    c.setFont("Helvetica-Bold", 20)
    c.drawString(100, height - 60, "Resumen para Facturación")
    c.setFont("Helvetica", 12)
    c.drawString(100, height - 100, f"Cliente: {cliente}")
    c.drawString(100, height - 120, f"Fecha de Entrega: {datetime.now().strftime('%d/%m/%Y')}")

    # Datos del producto
    y = height - 160
    texto_prod = f"Producto: {producto}"
    if len(texto_prod) > 75:
        c.setFont("Helvetica", 10)
    else:
        c.setFont("Helvetica", 12)
    c.drawString(100, y, texto_prod)
    c.setFont("Helvetica", 12)
    y -= 20
    c.drawString(100, y, f"Lote Interno (PT): {lote}"); y -= 18
    c.drawString(100, y, f"Batch Proveedor: {batch}"); y -= 18
    c.drawString(100, y, f"Cantidad: {cantidad} pzas"); y -= 30

    # Detalle de venta
    if lineas_detalle:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, y, "DETALLE DE VENTA"); y -= 20
        c.setFont("Helvetica", 10)
        c.drawString(100, y, "Concepto")
        c.drawString(340, y, "Cant.")
        c.drawString(400, y, "P. Unit.")
        c.drawString(490, y, "Subtotal")
        y -= 5
        c.line(100, y, 540, y)
        y -= 15
        c.setFont("Helvetica", 10)
        for linea in lineas_detalle:
            concepto = linea["concepto"]
            cant = linea["cantidad"]
            pu = linea["precio_unitario"]
            sub = linea["subtotal"]
            if len(concepto) > 35:
                concepto = concepto[:35] + "..."
            c.drawString(100, y, concepto)
            c.drawString(345, y, f"{cant}")
            c.drawString(400, y, f"${pu:,.2f}")
            c.drawString(490, y, f"${sub:,.2f}")
            y -= 15
        c.line(100, y, 540, y)
        y -= 20

    # Total
    c.setFont("Helvetica-Bold", 14)
    c.drawString(100, y, f"TOTAL A FACTURAR: ${total:,.2f}")

    c.save()
    buffer.seek(0)
    return buffer

def generar_pdf_orden_trabajo(orden_data, nombre_taller):
    """
    Genera la Hoja de Orden de Trabajo en PDF para el operario.
    orden_data: dict con todos los campos de la orden (incluye estatus y notas).
    """
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Encabezado
    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, height - 60, "ORDEN DE TRABAJO")
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 80, f"Taller: {nombre_taller}")
    c.drawString(50, height - 95, f"Folio: {orden_data.get('numero_orden', '')}")
    fecha = str(orden_data.get('fecha_creacion', ''))[:10]
    c.drawString(350, height - 95, f"Fecha: {fecha}")

    c.line(50, height - 110, width - 50, height - 110)

    # Datos del producto
    y = height - 140
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "DATOS DEL PRODUCTO"); y -= 20
    c.setFont("Helvetica", 11)
    c.drawString(50, y, f"Producto: {orden_data.get('producto', '')}"); y -= 18
    c.drawString(50, y, f"Cantidad: {orden_data.get('cantidad', '')} pzas"); y -= 18
    c.drawString(50, y, f"Tipo de operacion: {orden_data.get('tipo_operacion', '')}"); y -= 18
    req = "Si" if orden_data.get('requiere_ensamble') else "No"
    c.drawString(50, y, f"Requiere ensamble: {req}"); y -= 30

    # Estatus
    estatus = orden_data.get('estatus', 'Pendiente')
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, f"ESTATUS: {estatus}"); y -= 18
    if estatus == 'Cancelada':
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, "ORDEN CANCELADA"); y -= 18
    y -= 12

    # Asignacion
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "ASIGNACION"); y -= 20
    c.setFont("Helvetica", 11)
    c.drawString(50, y, f"Operario: {orden_data.get('operario') or '________'}"); y -= 18
    c.drawString(50, y, f"Maquina: {orden_data.get('maquina') or '________'}"); y -= 18
    c.drawString(50, y, f"Horas estimadas: {orden_data.get('horas_estimadas') or '____'} hrs"); y -= 18
    inicio = orden_data.get('hora_inicio')
    fin_est = orden_data.get('hora_fin_estimada')
    inicio_str = inicio.strftime("%H:%M") if inicio else "________"
    fin_str = fin_est.strftime("%H:%M") if fin_est else "________"
    c.drawString(50, y, f"Hora de inicio: {inicio_str}"); y -= 18
    c.drawString(50, y, f"Hora fin estimada: {fin_str}"); y -= 30

    # Ubicaciones
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "UBICACION DE INSUMOS"); y -= 20
    c.setFont("Helvetica", 11)
    c.drawString(50, y, f"Material: {orden_data.get('ubicacion_material') or '________'}"); y -= 18
    c.drawString(50, y, f"Consumibles: {orden_data.get('ubicacion_consumibles') or '________'}"); y -= 30

    # Notas
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "NOTAS:"); y -= 20
    c.setFont("Helvetica", 10)
    notas = orden_data.get('notas') or ''
    if notas:
        for i in range(0, len(notas), 80):
            c.drawString(50, y, notas[i:i+80]); y -= 15
    else:
        c.drawString(50, y, "____________________________________________________________"); y -= 18
        c.drawString(50, y, "____________________________________________________________"); y -= 18
    y -= 20

    # Firmas
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "RECIBIO (Operario)"); c.drawString(320, y, "ENTREGO (Supervisor)"); y -= 20
    c.setFont("Helvetica", 11)
    c.drawString(50, y, "Nombre: ____________________"); c.drawString(320, y, "Nombre: ____________________"); y -= 25
    c.drawString(50, y, "Firma: _____________________"); c.drawString(320, y, "Firma: _____________________"); y -= 25
    c.drawString(50, y, "Fecha: _____________________"); c.drawString(320, y, "Fecha: _____________________")

    c.save()
    buffer.seek(0)
    return buffer
