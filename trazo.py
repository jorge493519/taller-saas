# trazo.py
import streamlit as st
import math
import io
import json
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from utils import get_db

UNIDAD_FACTOR = {"mm": 1.0, "in": 25.4}

def _a_mm(v, u): return v * UNIDAD_FACTOR[u]

def _calcular_cono_truncado_paralelo(D, d, H, e, ref, N, unidad):
    D_mm = _a_mm(D, unidad); d_mm = _a_mm(d, unidad); H_mm = _a_mm(H, unidad); e_mm = _a_mm(e, unidad)
    if ref == "int": Dn, dn = D_mm + e_mm, d_mm + e_mm
    elif ref == "ext": Dn, dn = D_mm - e_mm, d_mm - e_mm
    else: Dn, dn = D_mm, d_mm
    R, r = Dn/2.0, dn/2.0
    if R <= r: return {"error": "El diámetro mayor debe ser mayor que el menor."}
    G = math.sqrt(H_mm**2 + (R - r)**2)
    R_sec = R * G / (R - r)
    r_sec = R_sec - G
    alpha_deg = 360.0 * R / R_sec
    alpha_rad = math.radians(alpha_deg)
    L_ext = R_sec * alpha_rad
    L_int = r_sec * alpha_rad
    sep_ext = L_ext / N if N > 0 else 0
    puntos = []
    dtheta_deg = alpha_deg / N if N > 0 else 0
    dtheta_rad = math.radians(dtheta_deg)
    for i in range(N + 1):
        theta_deg = dtheta_deg * i
        theta_rad = math.radians(theta_deg)
        x_ext = R_sec * math.sin(theta_rad); y_ext = R_sec * math.cos(theta_rad)
        x_int = r_sec * math.sin(theta_rad); y_int = r_sec * math.cos(theta_rad)
        if i < N:
            cuerda_ext = 2 * R_sec * math.sin(dtheta_rad / 2)
            sagita_ext = R_sec - math.sqrt(max(R_sec**2 - (cuerda_ext / 2) ** 2, 0))
        else:
            cuerda_ext = 0.0; sagita_ext = 0.0
        puntos.append({"i": i, "theta_deg": theta_deg, "x_ext": x_ext, "y_ext": y_ext,
                       "x_int": x_int, "y_int": y_int, "cuerda_ext": cuerda_ext,
                       "sagita_ext": sagita_ext, "altura_ralla": G})
    return {"Dn": Dn, "dn": dn, "R": R, "r": r, "G": G, "R_sec": R_sec, "r_sec": r_sec,
            "alpha_deg": alpha_deg, "L_ext": L_ext, "L_int": L_int, "sep_ext": sep_ext,
            "puntos": puntos, "N": N, "unidad": unidad,
            "D": D_mm, "d": d_mm, "H": H_mm}

def _fig_isometrico_3d(D, d, H, unidad):
    fig = plt.figure(figsize=(3.5, 3.5))
    ax = fig.add_subplot(111, projection='3d')
    R, r = D/2, d/2
    theta = [i*2*math.pi/80 for i in range(81)]
    for z, rad in [(0, R), (H, r)]:
        xs = [rad*math.cos(t) for t in theta]
        ys = [rad*math.sin(t) for t in theta]
        zs = [z]*len(theta)
        ax.plot(xs, ys, zs, 'k-', linewidth=0.8)
    for t in [0, math.pi/2, math.pi, 3*math.pi/2]:
        ax.plot([R*math.cos(t), r*math.cos(t)], [R*math.sin(t), r*math.sin(t)], [0, H], 'k-', linewidth=0.6)
    ax.set_title(f"3D D={D:.0f} d={d:.0f} H={H:.0f}", fontsize=7)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', dpi=120)
    plt.close(fig); buf.seek(0)
    return buf

def _fig_isometrico_2d(D, d, H, G, unidad):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4))
    ax = axs[0]; R, r = D/2, d/2
    ax.plot([-R, R], [0, 0], 'k-'); ax.plot([-r, r], [H, H], 'k-')
    ax.plot([-R, -r], [0, H], 'k-'); ax.plot([R, r], [0, H], 'k-')
    ax.set_aspect('equal'); ax.set_title("Alzado")
    ax.text(0, -H*0.12, f"D={D:.1f} {unidad}", ha='center')
    ax.text(0, H*1.08, f"d={d:.1f} {unidad}", ha='center')
    ax.text(R*0.55, H/2, f"G={G:.1f} {unidad}", ha='left')
    ax.axis('off')
    ax = axs[1]
    theta = [i*2*math.pi/100 for i in range(101)]
    ax.plot([R*math.cos(t) for t in theta], [R*math.sin(t) for t in theta], 'k-')
    ax.plot([r*math.cos(t) for t in theta], [r*math.sin(t) for t in theta], 'k-')
    ax.set_aspect('equal'); ax.set_title("Planta"); ax.axis('off')
    buf = io.BytesIO()
    plt.tight_layout(); plt.savefig(buf, format='png', dpi=150); plt.close(fig); buf.seek(0)
    return buf

def _fig_plantilla(puntos, R_sec, r_sec, alpha_deg, N, unidad):
    fig, ax = plt.subplots(figsize=(8, 8))
    ang = [math.radians(alpha_deg * i / 200) for i in range(201)]
    xs_ext = [R_sec*math.sin(a) for a in ang]; ys_ext = [R_sec*math.cos(a) for a in ang]
    xs_int = [r_sec*math.sin(a) for a in ang]; ys_int = [r_sec*math.cos(a) for a in ang]
    ax.plot(xs_ext, ys_ext, 'b-'); ax.plot(xs_int, ys_int, 'b-')
    ax.plot([0, xs_ext[0]], [0, ys_ext[0]], 'b-'); ax.plot([0, xs_ext[-1]], [0, ys_ext[-1]], 'b-')
    for p in puntos:
        a = math.radians(p["theta_deg"])
        ax.plot([r_sec*math.sin(a), R_sec*math.sin(a)], [r_sec*math.cos(a), R_sec*math.cos(a)], 'g--', linewidth=0.6)
        ax.text(R_sec*math.sin(a)*1.02, R_sec*math.cos(a)*1.02, str(p["i"]), fontsize=7, ha='center')
    ax.set_aspect('equal'); ax.set_title(f"Plantilla (N={N}, α={alpha_deg:.1f}°)")
    ax.axis('off')
    buf = io.BytesIO(); plt.tight_layout(); plt.savefig(buf, format='png', dpi=150); plt.close(fig); buf.seek(0)
    return buf

def mostrar(mi_taller, tipo_negocio="paileria"):
    st.subheader("🧮 Trazos de Pailería")
    tab_campo, tab_cnc = st.tabs(["📐 Campo", "⚙️ CNC"])
    with tab_campo:
        st.markdown("### Cono truncado paralelo")
        with st.form("form_cono_paralelo"):
            col1, col2, col3 = st.columns(3)
            with col1:
                unidad = st.selectbox("Unidad", ["mm", "in"], key="cono_unidad")
                D = st.number_input("Diámetro mayor (D)", min_value=0.0, value=1000.0, step=10.0)
                d = st.number_input("Diámetro menor (d)", min_value=0.0, value=500.0, step=10.0)
            with col2:
                H = st.number_input("Altura (H)", min_value=0.0, value=800.0, step=10.0)
                e = st.number_input("Espesor (e)", min_value=0.0, value=6.0, step=0.5)
                ref = st.selectbox("Referencia", ["int","ext","neutro"], format_func=lambda x: {"int":"Interior (+e)","ext":"Exterior (-e)","neutro":"Neutro"}[x])
            with col3:
                N = st.number_input("Divisiones (N)", min_value=4, value=16, step=1)
                modo = st.selectbox("Modo", ["automático","radial","cuerda"], format_func=lambda x: {"automático":"Automático","radial":"Radial","cuerda":"Cuerda/sagita"}[x])
                limite_radio = st.number_input("Límite radio (mm)", min_value=500.0, value=3000.0, step=100.0)
            calcular = st.form_submit_button("🧮 Calcular", type="primary")
        if calcular:
            res = _calcular_cono_truncado_paralelo(D, d, H, e, ref, int(N), unidad)
            if "error" in res: st.error(res["error"]); return
            st.session_state["trazo_resultado"] = res
            st.session_state["trazo_parametros"] = {"D":D,"d":d,"H":H,"e":e,"ref":ref,"N":int(N),"unidad":unidad,"modo":modo,"limite_radio":limite_radio}
        res = st.session_state.get("trazo_resultado")
        if res:
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("D neutro", f"{res['Dn']:.2f} mm"); c2.metric("d neutro", f"{res['dn']:.2f} mm")
            c3.metric("G", f"{res['G']:.2f} mm"); c4.metric("α", f"{res['alpha_deg']:.2f}°")
            c5,c6,c7,c8 = st.columns(4)
            c5.metric("R sector", f"{res['R_sec']:.2f} mm"); c6.metric("r sector", f"{res['r_sec']:.2f} mm")
            c7.metric("L ext", f"{res['L_ext']:.2f} mm"); c8.metric("L int", f"{res['L_int']:.2f} mm")
            st.info(f"Separación: {res['sep_ext']:.2f} mm")
            filas = [{"#":p["i"],"θ°":round(p["theta_deg"],3),"X":round(p["x_ext"],2),"Y":round(p["y_ext"],2),"Cuerda":round(p["cuerda_ext"],2),"Sagita":round(p["sagita_ext"],2),"Altura":round(p["altura_ralla"],2)} for p in res["puntos"]]
            st.dataframe(filas, use_container_width=True, hide_index=True)
    with tab_cnc:
        st.info("⚙️ DXF/SVG próximamente.")
