# utils.py
import psycopg2
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from barcode import Code128
from barcode.writer import ImageWriter
from datetime import datetime

# URL DIRECTA A SUPABASE (Transaction Pooler - Puerto 6543)
DATABASE_URL = "postgresql://postgres.werfcoacqzyxdrjzwhng:Goncar493519@aws-0-us-east-2.pooler.supabase.com:6543/postgres"

def get_db():
    # Conexión a PostgreSQL en la nube
    conn = psycopg2.connect(DATABASE_URL)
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

def generar_pdf_resumen_factura(cliente, producto, lote, batch, cantidad, precio_unitario, total):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setFont("Helvetica-Bold", 20); c.drawString(100, 750, "Resumen para Facturación")
    c.setFont("Helvetica", 12)
    c.drawString(100, 700, f"Cliente: {cliente}")
    c.drawString(100, 680, f"Fecha de Entrega: {datetime.now().strftime('%d/%m/%Y')}")
    
    texto_prod = f"Producto: {producto}"
    if len(texto_prod) > 70: c.setFont("Helvetica", 10)
    c.drawString(100, 660, texto_prod)
    c.setFont("Helvetica", 12)
    
    c.drawString(100, 640, f"Lote Interno (PT): {lote}")
    c.drawString(100, 620, f"Batch Proveedor: {batch}")
    c.drawString(100, 600, f"Cantidad: {cantidad} pzas")
    c.drawString(100, 580, f"Precio Unitario: ${precio_unitario:,.2f}")
    c.setFont("Helvetica-Bold", 14); c.drawString(100, 540, f"TOTAL A FACTURAR: ${total:,.2f}")
    c.save(); buffer.seek(0); return buffer