# trabajos.py
import streamlit as st
from datetime import datetime, timedelta
from utils import get_db, get_config_taller, siguiente_folio, logo_bytes
import io, base64, math, json
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

UNIDAD_LABEL = {"pza": "pza", "m": "m", "m2": "m²"}

def _parse_trazo(val):
    if val is None: return None
    if isinstance(val, dict): return val
    if isinstance(val, (bytes, bytearray)):
        try: return json.loads(val.decode("utf-8"))
        except Exception: return None
    if isinstance(val, str):
        try: return json.loads(val)
        except Exception: return None
    return None

def _marca_agua(c, width, height, texto, logo_img=None, alpha=0.10):
    c.saveState(); c.setFillAlpha(alpha)
    if logo_img:
        try: c.drawImage(ImageReader(io.BytesIO(logo_img)), width/2-150, height/2-150, width=300, height=300, mask='auto', preserveAspectRatio=True)
        except Exception: pass
    c.setFont("Helvetica-Bold", 48)
    c.translate(width/2, height/2); c.rotate(45); c.drawCentredString(0, 0, texto)
    c.restoreState()

def _fig_isometrico_3d(D, d, H, unidad, inclinado=False):
    fig = plt.figure(figsize=(3.5, 3.5))
    ax = fig.add_subplot(111, projection='3d')
    R, r = D/2, d/2
    theta = [i*2*math.pi/80 for i in range(81)]
    for z, rad, incl in [(0, R, False), (H, r, inclinado)]:
        xs = [rad*math.cos(t) for t in theta]; ys = [rad*math.sin(t) for t in theta]
        zs = [z + (0.2*H*math.cos(t) if incl else 0) for t in theta]
        ax.plot(xs, ys, zs, 'k-', linewidth=0.8)
    for t in [0, math.pi/2, math.pi, 3*math.pi/2]:
        zt = H + (0.2*H*math.cos(t) if inclinado else 0)
        ax.plot([R*math.cos(t), r*math.cos(t)], [R*math.sin(t), r*math.sin(t)], [0, zt], 'k-', linewidth=0.6)
    ax.set_title(f"3D D={D:.0f} d={d:.0f} H={H:.0f}", fontsize=7)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format='png', dpi=120); plt.close(fig); buf.seek(0)
    return buf

def _fig_isometrico_2d(D, d, H, G, unidad, inclinado=False):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4))
    ax = axs[0]; R, r = D/2, d/2
    ax.plot([-R, R], [0, 0], 'k-')
    if inclinado:
        ax.plot([-r, r], [H + 0.2*H, H - 0.2*H], 'k-')
        ax.plot([-R, -r], [0, H + 0.2*H], 'k-')
        ax.plot([R, r], [0, H - 0.2*H], 'k-')
    else:
        ax.plot([-r, r], [H, H], 'k-')
        ax.plot([-R, -r], [0, H], 'k-'); ax.plot([R, r], [0, H], 'k-')
    ax.set_aspect('equal'); ax.set_title("Alzado")
    ax.set_xlim(-R*1.5, R*1.5); ax.set_ylim(-H*0.3, H*1.35)
    ax.text(0, -H*0.16, f"D={D:.1f} {unidad}", ha='center')
    ax.text(0, H*1.18, f"d={d:.1f} {unidad}", ha='center')
    ax.text(R*0.85, H/2, f"G={G:.1f} {unidad}", ha='left')
    ax.text(-R*0.95, H/2, f"H={H:.1f} {unidad}", ha='right')
    ax.axis('off')
    ax = axs[1]
    theta = [i*2*math.pi/100 for i in range(101)]
    ax.plot([R*math.cos(t) for t in theta], [R*math.sin(t) for t in theta], 'k-')
    ax.plot([r*math.cos(t) for t in theta], [r*math.sin(t) for t in theta], 'k-')
    ax.set_aspect('equal'); ax.set_title("Planta"); ax.axis('off')
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format='png', dpi=150); plt.close(fig); buf.seek(0)
    return buf

def _fig_plantilla(puntos, R_sec, r_sec, alpha_deg, N, unidad, gap_ext=None, gap_int=None):
    fig, ax = plt.subplots(figsize=(10, 10))
    ang = [math.radians(alpha_deg * i / 200) for i in range(201)]
    xs_ext = [R_sec*math.sin(a) for a in ang]; ys_ext = [R_sec*math.cos(a) for a in ang]
    xs_int = [r_sec*math.sin(a) for a in ang]; ys_int = [r_sec*math.cos(a) for a in ang]
    ax.plot(xs_ext, ys_ext, 'b-', linewidth=1.2); ax.plot(xs_int, ys_int, 'b-', linewidth=1.2)
    ax.plot([0, xs_ext[0]], [0, ys_ext[0]], 'b-', linewidth=1.0); ax.plot([0, xs_ext[-1]], [0, ys_ext[-1]], 'b-', linewidth=1.0)
    for p in puntos:
        a = math.radians(p["theta_deg"])
        ax.plot([r_sec*math.sin(a), R_sec*math.sin(a)], [r_sec*math.cos(a), R_sec*math.cos(a)], 'g--', linewidth=0.5)
        ax.text(R_sec*math.sin(a)*1.015, R_sec*math.cos(a)*1.015, str(p["i"]), fontsize=6, ha='center')
    for i in range(len(puntos) - 1):
        p1 = puntos[i]; p2 = puntos[i+1]
        ax.plot([p1["x_ext"], p2["x_ext"]], [p1["y_ext"], p2["y_ext"]], 'r-', linewidth=0.8)
        ax.plot([p1["x_int"], p2["x_int"]], [p1["y_int"], p2["y_int"]], 'c-', linewidth=0.8)
    if len(puntos) > 1:
        p0 = puntos[0]; pN = puntos[-1]
        ax.plot([p0["x_ext"], pN["x_ext"]], [p0["y_ext"], pN["y_ext"]], 'm--', linewidth=1.0)
        ax.plot([p0["x_int"], pN["x_int"]], [p0["y_int"], pN["y_int"]], 'm--', linewidth=1.0)
        if gap_ext is not None:
            mx = (p0["x_ext"] + pN["x_ext"]) / 2; my = (p0["y_ext"] + pN["y_ext"]) / 2
            ax.text(mx*1.08, my*1.08, f"Cierre mayor = {gap_ext:.1f} {unidad}", fontsize=8, color='magenta', ha='center')
        if gap_int is not None:
            mx = (p0["x_int"] + pN["x_int"]) / 2; my = (p0["y_int"] + pN["y_int"]) / 2
            ax.text(mx*0.92, my*0.92, f"Cierre menor = {gap_int:.1f} {unidad}", fontsize=8, color='magenta', ha='center')
    ax.annotate('', xy=(R_sec*0.28, 0), xytext=(0, 0), arrowprops=dict(arrowstyle='->', color='gray', lw=0.9))
    ax.annotate('', xy=(0, R_sec*0.28), xytext=(0, 0), arrowprops=dict(arrowstyle='->', color='gray', lw=0.9))
    ax.text(R_sec*0.30, -R_sec*0.015, 'X', fontsize=10, color='gray')
    ax.text(-R_sec*0.02, R_sec*0.30, 'Y', fontsize=10, color='gray')
    ax.set_aspect('equal'); ax.set_title(f"Plantilla (N={N}, α={alpha_deg:.1f}°)", fontsize=12)
    ax.axis('off')
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format='png', dpi=150); plt.close(fig); buf.seek(0)
    return buf

def _fig_plantilla_triangulada(trazo_data):
    fig, ax = plt.subplots(figsize=(10, 10))
    puntos = trazo_data["puntos"]
    xb = [p["xb"] for p in puntos]; yb = [p["yb"] for p in puntos]
    ax.plot(xb + [xb[0]], yb + [yb[0]], 'b-', linewidth=1.0)
    xt = [p["xt"] for p in puntos]; yt = [p["yt"] for p in puntos]
    ax.plot(xt + [xt[0]], yt + [yt[0]], 'g-', linewidth=1.0)
    for p in puntos:
        ax.plot([p["xb"], p["xt"]], [p["yb"], p["yt"]], 'r--', linewidth=0.7)
    ax.set_aspect('equal'); ax.set_title("Plantilla triangulada (cono inclinado)", fontsize=12)
    ax.axis('off')
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format='png', dpi=150); plt.close(fig); buf.seek(0)
    return buf

# ─── CODO ───
def _fig_codo_2d(D, R_c, theta_deg, n_gajos, N, unidad):
    fig, ax = plt.subplots(figsize=(6, 5))
    R = D / 2
    th = math.radians(theta_deg)
    ang = [th * i / 50 for i in range(51)]
    xs = [R_c * math.sin(a) for a in ang]; ys = [R_c * (1 - math.cos(a)) for a in ang]
    ax.plot(xs, ys, 'k-')
    ax.plot([x + R * math.cos(a) for x, a in zip(xs, ang)], [y - R * math.sin(a) for y, a in zip(ys, ang)], 'k-')
    ax.plot([x - R * math.cos(a) for x, a in zip(xs, ang)], [y + R * math.sin(a) for y, a in zip(ys, ang)], 'k-')
    for j in range(1, n_gajos - 1):
        a_j = th * j / (n_gajos - 1)
        xc = R_c * math.sin(a_j); yc = R_c * (1 - math.cos(a_j))
        dx = R * math.cos(a_j); dy = -R * math.sin(a_j)
        ax.plot([xc - dx, xc + dx], [yc - dy, yc + dy], 'r--', linewidth=0.6)
        ax.text(xc + 1.2*R*math.sin(a_j), yc - 1.2*R*math.cos(a_j), f"G{j}", fontsize=6, color='red')
    ax.set_aspect('equal'); ax.set_title("Alzado codo (rallas de gajo)")
    ax.axis('off')
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format='png', dpi=150); plt.close(fig); buf.seek(0)
    return buf

def _fig_codo_3d(D, R_c, theta_deg, n_gajos, unidad):
    fig = plt.figure(figsize=(4, 4))
    ax = fig.add_subplot(111, projection='3d')
    R = D / 2
    th = math.radians(theta_deg)
    for a in [th * i / 40 for i in range(41)]:
        t = [i * 2 * math.pi / 30 for i in range(31)]
        xs = [(R_c + R * math.cos(tt)) * math.cos(a) for tt in t]
        ys = [(R_c + R * math.cos(tt)) * math.sin(a) for tt in t]
        zs = [R * math.sin(tt) for tt in t]
        ax.plot(xs, ys, zs, 'k-', linewidth=0.5)
    for j in range(1, n_gajos - 1):
        a_j = th * j / (n_gajos - 1)
        t = [i * 2 * math.pi / 30 for i in range(31)]
        xs = [(R_c + R * math.cos(tt)) * math.cos(a_j) for tt in t]
        ys = [(R_c + R * math.cos(tt)) * math.sin(a_j) for tt in t]
        zs = [R * math.sin(tt) for tt in t]
        ax.plot(xs, ys, zs, 'r--', linewidth=0.7)
    ax.set_title(f"Codo 3D D={D:.0f} R={R_c:.0f} θ={theta_deg:.0f}°", fontsize=7)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format='png', dpi=120); plt.close(fig); buf.seek(0)
    return buf

def _fig_plantilla_codo(Dn, theta_g, N, y_vals_pos, L_g, unidad):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ancho = math.pi * Dn / 2.0
    xs = [ancho * i / N for i in range(N + 1)]
    ax.plot([0, ancho], [0, 0], 'k-', linewidth=1.0)
    ax.plot(xs, y_vals_pos, 'r-', linewidth=1.2)
    ymax = max(y_vals_pos) if y_vals_pos else 1
    ax.plot([ancho, ancho], [0, ymax], 'k--', linewidth=0.6)
    ax.plot([0, ancho], [ymax + L_g, ymax + L_g], 'b--', linewidth=0.8)
    ax.text(ancho/2, ymax + L_g + 12, f"Tramo recto L_g = {L_g:.1f} {unidad}", fontsize=8, ha='center', color='blue')
    for i in range(N + 1):
        x_i = ancho * i / N
        ax.plot([x_i, x_i], [-10, ymax + L_g + 10], 'g--', linewidth=0.4)
        ax.text(x_i, ymax + L_g + 15, str(i), fontsize=6, ha='center')
    ax.text(ancho/2, -25, f"Ancho = π·Dn/2 = {ancho:.1f} {unidad} | θ gajo = {theta_g:.2f}°", ha='center', fontsize=8)
    ax.set_aspect('equal'); ax.set_title("Plantilla 1/2 gajo (curva + tramo recto)")
    ax.axis('off')
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format='png', dpi=150); plt.close(fig); buf.seek(0)
    return buf

def _fig_gajo_completo(Dn, N, y_vals_pos, L_g, unidad):
    fig, ax = plt.subplots(figsize=(10, 6))
    ancho = math.pi * Dn
    xs = [ancho * i / N for i in range(N + 1)]
    ax.plot(xs, y_vals_pos, 'r-', linewidth=1.2)
    ymax = max(y_vals_pos)
    ymin = min(y_vals_pos)
    ys_sup = [ymax + L_g - (y - ymin) for y in y_vals_pos]
    ax.plot(xs, ys_sup, 'r-', linewidth=1.2)
    ax.plot([0, 0], [y_vals_pos[0], ys_sup[0]], 'k-', linewidth=1.0)
    ax.plot([ancho, ancho], [y_vals_pos[-1], ys_sup[-1]], 'k-', linewidth=1.0)
    for i in range(N + 1):
        x_i = ancho * i / N
        # Ralla vertical exactamente de la curva inferior a la superior
        ax.plot([x_i, x_i], [y_vals_pos[i], ys_sup[i]], 'g--', linewidth=0.4)
        ax.text(x_i, max(ys_sup) + 8, str(i), fontsize=6, ha='center')
    ax.text(ancho/2, -25, f"Ancho = π·Dn = {ancho:.1f} {unidad} | L_g = {L_g:.1f} {unidad}", ha='center', fontsize=8)
    ax.set_aspect('equal'); ax.set_title("Gajo completo (curva inferior + curva superior + tramo recto)")
    ax.axis('off')
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format='png', dpi=150); plt.close(fig); buf.seek(0)
    return buf

def _hoja_cliente(c, trabajo, materiales, nombre, folio, marca, logo_img, trazo_data, copia_label):
    width, height = letter
    _marca_agua(c, width, height, marca, logo_img)
    c.setFont("Helvetica-Bold", 18); c.drawString(50, height-60, f"ORDEN DE TRABAJO — {copia_label}")
    c.setFont("Helvetica", 10)
    c.drawString(50, height-80, f"Taller: {nombre}"); c.drawString(50, height-95, f"Folio: {folio}")
    c.drawString(350, height-95, f"Fecha pedido: {str(trabajo.get('creado_en',''))[:10]}")
    c.line(50, height-110, width-50, height-110); y = height-140
    c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "DATOS DEL TRABAJO"); y -= 20
    c.setFont("Helvetica", 11)
    c.drawString(50, y, f"Cliente: {trabajo.get('cliente','')}"); y -= 18
    c.drawString(50, y, f"Descripción: {trabajo.get('descripcion','')}"); y -= 18
    c.drawString(50, y, f"Cantidad: {trabajo.get('cantidad',1)}"); y -= 18
    c.drawString(50, y, f"Fecha entrega tentativa: {trabajo.get('fecha_entrega','')}"); y -= 18
    c.drawString(50, y, f"Precio total: ${trabajo.get('precio',0):,.2f}"); y -= 18
    c.drawString(50, y, f"Anticipo: ${trabajo.get('anticipo',0):,.2f}"); y -= 18
    c.drawString(50, y, f"Saldo pendiente: ${trabajo.get('precio',0)-trabajo.get('anticipo',0):,.2f}"); y -= 18
    c.drawString(50, y, f"Material proporcionado por cliente: {'Sí' if trabajo.get('material_cliente') else 'No'}"); y -= 18
    c.drawString(50, y, f"Trazador/Supervisor: {trabajo.get('trazador','') or '—'}"); y -= 24
    if materiales:
        c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "MATERIAL A USAR"); y -= 18
        c.setFont("Helvetica", 10)
        for m in materiales:
            c.drawString(60, y, f"- {str(m[0])[:50]} x{m[1]} {UNIDAD_LABEL.get(m[2] if len(m)>2 else 'pza','pza')}"); y -= 14
        y -= 6
    obs = trabajo.get("observaciones") or ""
    warns = (trazo_data or {}).get("warnings", []) if trazo_data else []
    if obs or warns:
        c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "OBSERVACIONES TÉCNICAS"); y -= 16
        c.setFont("Helvetica", 10)
        for w in warns:
            for i in range(0, len(w), 90): c.drawString(50, y, w[i:i+90]); y -= 13
        if obs:
            for i in range(0, len(obs), 90): c.drawString(50, y, obs[i:i+90]); y -= 13
        y -= 8
    c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "NOTAS:"); y -= 16
    c.setFont("Helvetica", 10)
    notas = trabajo.get("notas") or ""
    for i in range(0, len(notas), 80): c.drawString(50, y, notas[i:i+80]); y -= 14
    y -= 24
    c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "FIRMA CLIENTE"); c.drawString(320, y, "FIRMA TALLER"); y -= 30
    c.setFont("Helvetica", 11)
    c.drawString(50, y, "Nombre: ____________________"); c.drawString(320, y, "Nombre: ____________________"); y -= 25
    c.drawString(50, y, "Firma: _____________________"); c.drawString(320, y, "Firma: _____________________"); y -= 25
    c.drawString(50, y, "Fecha: _____________________"); c.drawString(320, y, "Fecha: _____________________")
    c.showPage()

def _hoja_operario(c, trabajo, materiales, nombre, folio, marca, logo_img):
    width, height = letter
    _marca_agua(c, width, height, marca, logo_img)
    c.setFont("Helvetica-Bold", 18); c.drawString(50, height-60, "ORDEN DE TRABAJO — OPERARIO")
    c.setFont("Helvetica", 10)
    c.drawString(50, height-80, f"Taller: {nombre}"); c.drawString(50, height-95, f"Folio: {folio}")
    c.drawString(350, height-95, f"Fecha: {str(trabajo.get('creado_en',''))[:10]}")
    c.line(50, height-110, width-50, height-110); y = height-140
    c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "DATOS DEL TRABAJO"); y -= 20
    c.setFont("Helvetica", 11)
    c.drawString(50, y, f"Cliente: {trabajo.get('cliente','')}"); y -= 18
    c.drawString(50, y, f"Descripción: {trabajo.get('descripcion','')}"); y -= 18
    c.drawString(50, y, f"Cantidad: {trabajo.get('cantidad',1)}"); y -= 18
    c.drawString(50, y, f"Fecha entrega: {trabajo.get('fecha_entrega','')}"); y -= 18
    c.drawString(50, y, f"Trazador/Supervisor: {trabajo.get('trazador','') or '—'}"); y -= 24
    if materiales:
        c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "MATERIAL A USAR"); y -= 18
        c.setFont("Helvetica", 10)
        for m in materiales:
            c.drawString(60, y, f"- {str(m[0])[:50]} x{m[1]} {UNIDAD_LABEL.get(m[2] if len(m)>2 else 'pza','pza')}"); y -= 14
        y -= 6
    c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "NOTAS:"); y -= 16
    c.setFont("Helvetica", 10)
    notas = trabajo.get("notas") or ""
    for i in range(0, len(notas), 80): c.drawString(50, y, notas[i:i+80]); y -= 14
    y -= 24
    c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "RECIBIÓ (Operario)"); c.drawString(320, y, "ENTREGÓ (Supervisor)"); y -= 30
    c.setFont("Helvetica", 11)
    c.drawString(50, y, "Nombre: ____________________"); c.drawString(320, y, "Nombre: ____________________"); y -= 25
    c.drawString(50, y, "Firma: _____________________"); c.drawString(320, y, "Firma: _____________________"); y -= 25
    c.drawString(50, y, "Fecha: _____________________"); c.drawString(320, y, "Fecha: _____________________")
    c.showPage()

def generar_pdf_trabajo(trabajo, materiales, nombre_taller, config=None, logo_img=None, trazo_data=None):
    buffer = io.BytesIO(); c = canvas.Canvas(buffer, pagesize=letter); width, height = letter
    cfg = config or {}; nombre = cfg.get("nombre_comercial") or nombre_taller
    folio = trabajo.get("folio") or f"TRAB-{trabajo.get('id')}"
    marca = f"{nombre} — {folio} — COPIA NO VÁLIDA SIN FIRMA"

    _hoja_cliente(c, trabajo, materiales, nombre, folio, marca, logo_img, trazo_data, "COPIA CLIENTE")
    _hoja_cliente(c, trabajo, materiales, nombre, folio, marca, logo_img, trazo_data, "COPIA TALLER (FIRMADA)")
    _hoja_operario(c, trabajo, materiales, nombre, folio, marca, logo_img)

    if trazo_data:
        tipo = trazo_data.get("tipo")
        _marca_agua(c, width, height, marca, logo_img)
        c.setFont("Helvetica-Bold", 18); c.drawString(50, height-60, "VISTA ISOMÉTRICA")
        c.setFont("Helvetica", 10); c.drawString(50, height-80, f"Taller: {nombre} | Folio: {folio}")
        c.line(50, height-100, width-50, height-100)
        if tipo == "codo":
            img2d = _fig_codo_2d(trazo_data["D"], trazo_data["R_c"], trazo_data["theta_deg"], trazo_data["n_gajos"], trazo_data["N"], trazo_data["unidad"])
            c.drawImage(ImageReader(img2d), 50, height-420, width=width-100, height=300, preserveAspectRatio=True)
            img3d = _fig_codo_3d(trazo_data["D"], trazo_data["R_c"], trazo_data["theta_deg"], trazo_data["n_gajos"], trazo_data["unidad"])
            c.drawImage(ImageReader(img3d), width-210, height-230, width=160, height=160, preserveAspectRatio=True)
            y = height-460
            c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "RESUMEN DEL CÁLCULO"); y -= 18
            c.setFont("Helvetica", 10)
            radio_tipo = trazo_data.get("radio_tipo", "Personalizado")
            if radio_tipo.startswith("Corto"):
                radio_txt = f"Corto (1D = 1 × Dn) — R = {trazo_data['R_c']:.2f} mm"
            elif radio_tipo.startswith("Largo"):
                radio_txt = f"Largo (1.5D = 1.5 × Dn) — R = {trazo_data['R_c']:.2f} mm"
            else:
                radio_txt = f"Personalizado — R = {trazo_data['R_c']:.2f} mm"
            c.drawString(50, y, f"D = {trazo_data['D']:.2f} mm | Dn = {trazo_data['Dn']:.2f} mm | e = {trazo_data['e']:.2f} mm"); y -= 14
            c.drawString(50, y, f"Radio: {radio_txt}"); y -= 14
            c.drawString(50, y, f"θ = {trazo_data['theta_deg']:.1f}° | θ gajo = {trazo_data['theta_g']:.2f}° | Gajos: {trazo_data['n_gajos']} (2 medios + {trazo_data['n_gajos']-2} completos)"); y -= 14
            c.drawString(50, y, f"N = {trazo_data['N']} | L gajo = {trazo_data['puntos'][0]['L_g']:.2f} mm | Offset y = {trazo_data.get('offset_y',0):.2f} mm")
            c.showPage()

            # HOJA 4 CODO: PLANTILLA 1/2 GAJO + TABLA
            _marca_agua(c, width, height, marca, logo_img)
            c.setFont("Helvetica-Bold", 18); c.drawString(50, height-60, "PLANTILLA 1/2 GAJO (CODO)")
            c.setFont("Helvetica", 10); c.drawString(50, height-80, f"Taller: {nombre} | Folio: {folio} | N={trazo_data['N']} | θ gajo={trazo_data['theta_g']:.1f}° | {radio_txt}")
            c.line(50, height-100, width-50, height-100)
            y_vals_pos = [p["y_i_pos"] for p in trazo_data["puntos"]]
            L_g = trazo_data["puntos"][0]["L_g"]
            imgp = _fig_plantilla_codo(trazo_data["Dn"], trazo_data["theta_g"], trazo_data["N"], y_vals_pos, L_g, trazo_data["unidad"])
            c.drawImage(ImageReader(imgp), 50, height-500, width=width-100, height=350, preserveAspectRatio=True)
            y = height-515
            c.setFont("Helvetica-Bold", 8)
            c.drawString(40, y, "#"); c.drawString(70, y, "Cota"); c.drawString(140, y, "L real")
            y -= 10; c.setFont("Helvetica", 7)
            for p in trazo_data["puntos"]:
                c.drawString(40, y, str(p["i"]))
                c.drawString(70, y, f"{p['y_i_pos']:.1f}")
                c.drawString(140, y, f"{p.get('L_real',0):.1f}")
                y -= 10
                if y < 60:
                    c.showPage(); _marca_agua(c, width, height, marca, logo_img); y = height-60; c.setFont("Helvetica", 7)
            c.showPage()

            # HOJA 5 CODO: GAJO COMPLETO + TABLA + NOTA
            _marca_agua(c, width, height, marca, logo_img)
            c.setFont("Helvetica-Bold", 18); c.drawString(50, height-60, "GAJO COMPLETO (CODO)")
            c.setFont("Helvetica", 10); c.drawString(50, height-80, f"Taller: {nombre} | Folio: {folio} | N={trazo_data['N']} | θ gajo={trazo_data['theta_g']:.1f}° | L_g={L_g:.1f} mm")
            c.line(50, height-100, width-50, height-100)
            imgc = _fig_gajo_completo(trazo_data["Dn"], trazo_data["N"], y_vals_pos, L_g, trazo_data["unidad"])
            c.drawImage(ImageReader(imgc), 50, height-500, width=width-100, height=350, preserveAspectRatio=True)
            y = height-515
            c.setFont("Helvetica-Bold", 8)
            c.drawString(40, y, "#"); c.drawString(60, y, "Cota inf"); c.drawString(120, y, "Cota sup"); c.drawString(190, y, "L real")
            y -= 10; c.setFont("Helvetica", 7)
            ymax = max(y_vals_pos) if y_vals_pos else 1
            ymin = min(y_vals_pos) if y_vals_pos else 0
            for p in trazo_data["puntos"]:
                y_inf = p["y_i_pos"]
                y_sup = ymax + L_g - (p["y_i_pos"] - ymin)
                c.drawString(40, y, str(p["i"]))
                c.drawString(60, y, f"{y_inf:.1f}")
                c.drawString(120, y, f"{y_sup:.1f}")
                c.drawString(190, y, f"{p.get('L_real',0):.1f}")
                y -= 10
                if y < 60:
                    c.showPage(); _marca_agua(c, width, height, marca, logo_img); y = height-60; c.setFont("Helvetica", 7)
            # Nota al pie
            c.setFont("Helvetica-Oblique", 7)
            c.drawString(50, 40, "Las divisiones (rallas) son las mismas en ambas curvas (tomadas de la boca redonda). "
                                "Cota inf = altura de la curva inferior desde la línea base; Cota sup = altura de la curva superior desde la línea base; "
                                "L real = distancia entre puntos consecutivos.")
            c.showPage()
        else:
            inclinado = tipo == "cono_truncado_inclinado"
            img2d = _fig_isometrico_2d(trazo_data["D"], trazo_data["d"], trazo_data["H"], trazo_data.get("G", 0), trazo_data["unidad"], inclinado=inclinado)
            c.drawImage(ImageReader(img2d), 50, height-420, width=width-100, height=300, preserveAspectRatio=True)
            img3d = _fig_isometrico_3d(trazo_data["D"], trazo_data["d"], trazo_data["H"], trazo_data["unidad"], inclinado=inclinado)
            c.drawImage(ImageReader(img3d), width-210, height-230, width=160, height=160, preserveAspectRatio=True)
            y = height-460
            c.setFont("Helvetica-Bold", 12); c.drawString(50, y, "RESUMEN DEL CÁLCULO"); y -= 18
            c.setFont("Helvetica", 10)
            if inclinado:
                c.drawString(50, y, f"D = {trazo_data['D']:.2f} mm | d = {trazo_data['d']:.2f} mm | H = {trazo_data['H']:.2f} mm"); y -= 14
                c.drawString(50, y, f"Inclinación: {trazo_data.get('modo_incl')} = {trazo_data.get('valor_incl')}"); y -= 14
                c.drawString(50, y, f"N: {trazo_data['N']} | Plantilla por triangulación")
            else:
                c.drawString(50, y, f"D neutro: {trazo_data['Dn']:.2f} mm | d neutro: {trazo_data['dn']:.2f} mm"); y -= 14
                c.drawString(50, y, f"G: {trazo_data['G']:.2f} mm | α: {trazo_data['alpha_deg']:.2f}°"); y -= 14
                c.drawString(50, y, f"R = {trazo_data['R_sec']:.2f} mm | r = {trazo_data['r_sec']:.2f} mm"); y -= 14
                c.drawString(50, y, f"L = {trazo_data['L_ext']:.2f} mm | l = {trazo_data['L_int']:.2f} mm"); y -= 14
                c.drawString(50, y, f"Cierre mayor = {trazo_data.get('gap_ext',0):.2f} mm | Cierre menor = {trazo_data.get('gap_int',0):.2f} mm"); y -= 14
                c.drawString(50, y, f"N: {trazo_data['N']} | Separación: {trazo_data['sep_ext']:.2f} mm")
            c.showPage()

            _marca_agua(c, width, height, marca, logo_img)
            if inclinado:
                c.setFont("Helvetica-Bold", 18); c.drawString(50, height-60, "PLANTILLA DESPLEGADA (TRAZO INCLINADO)")
                c.setFont("Helvetica", 10); c.drawString(50, height-80, f"Taller: {nombre} | Folio: {folio} | N={trazo_data['N']}")
                c.line(50, height-100, width-50, height-100)
                imgp = _fig_plantilla_triangulada(trazo_data)
                c.drawImage(ImageReader(imgp), 50, height-600, width=width-100, height=455, preserveAspectRatio=True)
                y = height-615
                c.setFont("Helvetica-Bold", 8)
                c.drawString(40, y, "#"); c.drawString(58, y, "φ°"); c.drawString(95, y, "L real"); c.drawString(160, y, "C. base"); c.drawString(230, y, "C. boca")
                y -= 10; c.setFont("Helvetica", 7)
                for p in trazo_data["puntos"]:
                    c.drawString(40, y, str(p["i"])); c.drawString(58, y, f"{p['phi_deg']:.1f}"); c.drawString(95, y, f"{p['L_real']:.1f}")
                    c.drawString(160, y, f"{p.get('cuerda_base',0):.1f}"); c.drawString(230, y, f"{p.get('cuerda_boca',0):.1f}")
                    y -= 10
                    if y < 60:
                        c.showPage(); _marca_agua(c, width, height, marca, logo_img); y = height-60; c.setFont("Helvetica", 7)
                c.showPage()
            else:
                c.setFont("Helvetica-Bold", 18); c.drawString(50, height-60, "PLANTILLA DESPLEGADA (TRAZO)")
                c.setFont("Helvetica", 10); c.drawString(50, height-80, f"Taller: {nombre} | Folio: {folio} | N={trazo_data['N']} | α={trazo_data['alpha_deg']:.1f}°")
                c.line(50, height-100, width-50, height-100)
                c.setFont("Helvetica-Bold", 10)
                c.drawString(50, height-118, f"R = {trazo_data['R_sec']:.2f} mm | r = {trazo_data['r_sec']:.2f} mm | "
                                              f"L = {trazo_data['L_ext']:.2f} mm | l = {trazo_data['L_int']:.2f} mm | α = {trazo_data['alpha_deg']:.1f}°")
                c.drawString(50, height-132, f"Cierre mayor = {trazo_data.get('gap_ext',0):.2f} mm | Cierre menor = {trazo_data.get('gap_int',0):.2f} mm")
                imgp = _fig_plantilla(trazo_data["puntos"], trazo_data["R_sec"], trazo_data["r_sec"], trazo_data["alpha_deg"], trazo_data["N"], trazo_data["unidad"], gap_ext=trazo_data.get("gap_ext"), gap_int=trazo_data.get("gap_int"))
                c.drawImage(ImageReader(imgp), 50, height-600, width=width-100, height=455, preserveAspectRatio=True)
                y = height-615
                c.setFont("Helvetica-Bold", 8)
                c.drawString(40, y, "#"); c.drawString(58, y, "θ°"); c.drawString(95, y, "X"); c.drawString(145, y, "Y")
                c.drawString(195, y, "C. mayor"); c.drawString(255, y, "C. menor")
                c.drawString(315, y, "Sag. may"); c.drawString(370, y, "Sag. men"); c.drawString(425, y, "Altura")
                y -= 10; c.setFont("Helvetica", 7)
                for p in trazo_data["puntos"]:
                    c.drawString(40, y, str(p["i"])); c.drawString(58, y, f"{p['theta_deg']:.1f}")
                    c.drawString(95, y, f"{p['x_ext']:.1f}"); c.drawString(145, y, f"{p['y_ext']:.1f}")
                    c.drawString(195, y, f"{p.get('cuerda_ext',0):.1f}"); c.drawString(255, y, f"{p.get('cuerda_int',0):.1f}")
                    c.drawString(315, y, f"{p.get('sagita_ext',0):.2f}"); c.drawString(370, y, f"{p.get('sagita_int',0):.2f}")
                    c.drawString(425, y, f"{p['altura_ralla']:.1f}")
                    y -= 10
                    if y < 60:
                        c.showPage(); _marca_agua(c, width, height, marca, logo_img); y = height-60; c.setFont("Helvetica", 7)
                c.showPage()
    c.save(); buffer.seek(0); return buffer

def mostrar(mi_taller):
    st.subheader("📝 Trabajos")
    conn = get_db(); cursor = conn.cursor(); cfg = get_config_taller(mi_taller)
    cursor.execute("SELECT tipo_negocio FROM usuarios WHERE tenant_id = %s LIMIT 1", (mi_taller,))
    row = cursor.fetchone(); tipo_negocio = row[0] if row and row[0] else "herreria"
    cursor.execute("SELECT producto, SUM(cantidad) FROM recepciones WHERE tenant_id=%s GROUP BY producto HAVING SUM(cantidad)>0", (mi_taller,))
    productos_stock = cursor.fetchall()
    cursor.execute("SELECT DISTINCT categoria FROM catalogo_productos WHERE (tenant_id=%s OR (es_global=TRUE AND tipo_negocio=%s)) AND categoria IS NOT NULL ORDER BY categoria", (mi_taller, tipo_negocio))
    categorias = [c[0] for c in cursor.fetchall()]
    cursor.execute("SELECT nombre FROM catalogo_clientes WHERE tenant_id=%s ORDER BY nombre", (mi_taller,))
    clientes_db = cursor.fetchall(); lista_clientes = ["Público en general"] + [c[0] for c in clientes_db] if clientes_db else ["Público en general"]
    if "trabajo_materiales_temp" not in st.session_state: st.session_state["trabajo_materiales_temp"] = []

    st.markdown("### ➕ Nuevo trabajo")
    col1, col2 = st.columns(2)
    with col1:
        cliente = st.selectbox("Cliente", lista_clientes, key="trab_cliente")
        descripcion = st.text_input("¿Qué hay que hacer?", key="trab_desc")
    with col2:
        fecha_entrega = st.date_input("¿Para cuándo?", key="trab_fecha")
        precio = st.number_input("¿Cuánto cobras? ($)", min_value=0.0, value=0.0, step=50.0, key="trab_precio")
    anticipo = st.number_input("Anticipo recibido ($)", min_value=0.0, value=0.0, step=50.0, key="trab_anticipo")
    saldo = precio - anticipo
    st.info(f"💰 Saldo pendiente: **${saldo:,.2f}**")
    material_cliente = st.checkbox("El cliente llevó el material", key="trab_mat_cli")
    trazador = st.text_input("Trazador / Supervisor", value=st.session_state.get("name",""), key="trab_trazador")

    st.markdown("#### Material a usar (opcional)")
    if categorias:
        categoria_sel = st.selectbox("Categoría", categorias, key="trab_cat")
        cursor.execute("SELECT nombre, unidad FROM catalogo_productos WHERE (tenant_id=%s OR (es_global=TRUE AND tipo_negocio=%s)) AND categoria=%s ORDER BY nombre", (mi_taller, tipo_negocio, categoria_sel))
        prods_cat = cursor.fetchall()
        if prods_cat:
            stock_dict = {p[0]: p[1] for p in productos_stock}
            unidad_dict = {p[0]: (p[1] or "pza") for p in prods_cat}
            opciones = []
            for np_, up in prods_cat:
                disp = stock_dict.get(np_, 0); lu = UNIDAD_LABEL.get(up or "pza", up or "pza")
                opciones.append(f"{np_} - Disp: {disp} {lu}" if disp > 0 else f"{np_} - Sin stock ({lu})")
            cp, cc, ca = st.columns([4, 1, 1])
            with cp: prod_sel = st.selectbox("Producto", opciones, key="trab_prod_sel")
            pn = prod_sel.rsplit(" - ", 1)[0]; us = unidad_dict.get(pn, "pza"); lus = UNIDAD_LABEL.get(us, us)
            with cc: cant_mat = st.number_input(f"Cantidad ({lus})", min_value=0.0, value=1.0, step=0.5, key="trab_cant_mat")
            with ca:
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("➕ Agregar", key="trab_btn_add_mat"):
                    if cant_mat <= 0: st.warning("⚠️ La cantidad debe ser mayor a 0.")
                    else:
                        st.session_state["trabajo_materiales_temp"].append({"producto": pn, "cantidad": cant_mat, "unidad": us}); st.rerun()
    if st.session_state["trabajo_materiales_temp"]:
        st.markdown("**Materiales agregados:**"); st.dataframe(st.session_state["trabajo_materiales_temp"], use_container_width=True)
        if st.button("🗑️ Limpiar material", key="trab_btn_clear_mat"): st.session_state["trabajo_materiales_temp"] = []; st.rerun()
    else:
        st.warning("⚠️ No has agregado material al trabajo. Si querías agregar, haz clic en ➕ Agregar antes de guardar.")

    notas = st.text_area("Notas (opcional)", key="trab_notas")
    if st.button("💾 Guardar trabajo", type="primary", key="trab_btn_save"):
        if not descripcion: st.error("❌ Escribe la descripción del trabajo.")
        else:
            folio, _, _ = siguiente_folio(mi_taller)
            cursor.execute("""INSERT INTO trabajos (tenant_id, cliente, descripcion, cantidad, fecha_entrega, material_cliente, mano_obra, anticipo, notas, estatus, folio, trazador)
                VALUES (%s,%s,%s,1,%s,%s,%s,%s,%s,'Pendiente',%s,%s) RETURNING id""",
                (mi_taller, cliente, descripcion, fecha_entrega.strftime("%Y-%m-%d"), material_cliente, precio, anticipo, notas, folio, trazador))
            trabajo_id = cursor.fetchone()[0]
            for m in st.session_state["trabajo_materiales_temp"]:
                cursor.execute("INSERT INTO trabajo_materiales (trabajo_id, producto, lote, batch, cantidad) VALUES (%s,%s,'','',%s)", (trabajo_id, m["producto"], m["cantidad"]))
                cursor.execute("INSERT INTO recepciones (tenant_id, producto, lote, batch_proveedor, cantidad, fecha, unidad, nota) VALUES (%s,%s,'','',%s,%s,%s,%s)", (mi_taller, m["producto"], -m["cantidad"], datetime.now().isoformat(), m.get("unidad", "pza"), f"Consumo trabajo #{trabajo_id}"))
            if saldo > 0:
                hoy = datetime.now(); venc = hoy + timedelta(days=30)
                cursor.execute("""INSERT INTO facturas (tenant_id, cliente, monto, fecha_emision, fecha_pago, fecha_pago_real, estado, folio_real)
                    VALUES (%s,%s,%s,%s,%s,NULL,'En Tránsito (Pendiente de Calidad)',%s) RETURNING id""",
                    (mi_taller, cliente, saldo, hoy.strftime("%Y-%m-%d"), venc.strftime("%Y-%m-%d"), f"TRAB-{folio}"))
                fid = cursor.fetchone()[0]
                cursor.execute("INSERT INTO detalle_facturas (tenant_id, factura_id, concepto, cantidad, precio_unitario, subtotal) VALUES (%s,%s,%s,1,%s,%s)", (mi_taller, fid, descripcion, saldo, saldo))
            conn.commit(); st.session_state["trabajo_materiales_temp"] = []; st.success(f"✅ Trabajo {folio} guardado (ID {trabajo_id})."); st.rerun()

    st.divider(); st.markdown("### 📋 Trabajos registrados")
    cursor.execute("SELECT id, cliente, descripcion, cantidad, fecha_entrega, material_cliente, mano_obra, anticipo, notas, estatus, creado_en, folio, trazador, observaciones FROM trabajos WHERE tenant_id=%s ORDER BY id DESC", (mi_taller,))
    trabajos = cursor.fetchall(); cursor.close()
    if not trabajos: st.info("No hay trabajos registrados."); return
    for t in trabajos:
        tid, cli, desc, cant, f_ent, mat_cli, mo, anticipo, notas, estatus, creado, folio, trazador, obs = t
        icono = "🟡" if estatus == "Pendiente" else ("🔵" if estatus == "En proceso" else ("🟢" if estatus == "Terminado" else "📤"))
        saldo = mo - anticipo
        obs_icon = " 📝" if obs else ""
        st.markdown(f"**{icono} {folio or f'#{tid}'}**{obs_icon} - {cli} | {desc} | Entrega: {f_ent} | Total: ${mo:,.2f} | Anticipo: ${anticipo:,.2f} | Saldo: ${saldo:,.2f} | {estatus}")
        col_b1, col_b2, col_b3, col_b4 = st.columns(4)
        with col_b1:
            if estatus == "Pendiente" and st.button("▶️ Empezar", key=f"ini_{tid}"):
                cur2 = conn.cursor(); cur2.execute("UPDATE trabajos SET estatus='En proceso' WHERE id=%s", (tid,)); conn.commit(); cur2.close(); st.rerun()
        with col_b2:
            if estatus == "En proceso" and st.button("✅ Terminar", key=f"fin_{tid}"):
                cur2 = conn.cursor(); cur2.execute("UPDATE trabajos SET estatus='Terminado' WHERE id=%s", (tid,)); conn.commit(); cur2.close(); st.rerun()
        with col_b3:
            if estatus == "Terminado" and st.button("📤 Entregar", key=f"ent_{tid}"):
                cur2 = conn.cursor(); cur2.execute("UPDATE trabajos SET estatus='Entregado' WHERE id=%s", (tid,)); conn.commit(); cur2.close(); st.rerun()
        with col_b4:
            if st.button("🧮 Trazo", key=f"trazo_{tid}"):
                st.session_state["trazo_trabajo_id"] = tid
                st.info("Ve a la pestaña 🧮 Trazos para calcular/guardar/imprimir el trazo de este trabajo.")
