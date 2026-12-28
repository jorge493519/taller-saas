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

def guardar_trazo(mi_taller, trabajo_id, parametros, resultado, usuario):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO trazos (tenant_id, trabajo_id, tipo_trazo, parametros, resultado, usuario)
        VALUES (%s, %s, 'cono_truncado_paralelo', %s, %s, %s)
        RETURNING id
    """, (mi_taller, trabajo_id, json.dumps(parametros), json.dumps(resultado), usuario))
    tid = cursor.fetchone()[0]
    conn.commit(); cursor.close()
    return tid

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
            if res["sep_ext"] > 100:
                st.warning("⚠️ Separación > 100 mm. Aumenta N para mejor aproximación.")
            elif res["sep_ext"] < 25:
                st.warning("⚠️ Separación < 25 mm. Disminuye N para trazar más cómodo.")
            filas = [{"#":p["i"],"θ°":round(p["theta_deg"],3),"X":round(p["x_ext"],2),"Y":round(p["y_ext"],2),"Cuerda":round(p["cuerda_ext"],2),"Sagita":round(p["sagita_ext"],2),"Altura":round(p["altura_ralla"],2)} for p in res["puntos"]]
            st.dataframe(filas, use_container_width=True, hide_index=True)

            # Guardar en trabajo
            st.divider()
            st.markdown("### Guardar trazo en un trabajo")
            conn = get_db(); cursor = conn.cursor()
            cursor.execute("SELECT id, folio, descripcion FROM trabajos WHERE tenant_id = %s ORDER BY id DESC LIMIT 20", (mi_taller,))
            trabajos = cursor.fetchall(); cursor.close()
            opciones = [(t[0], f"{t[1] or t[0]} - {t[2][:40]}") for t in trabajos] if trabajos else []
            if opciones:
                labels = [o[1] for o in opciones]
                sel = st.selectbox("Trabajo", labels, key="trazo_trabajo_sel")
                id_trabajo = opciones[labels.index(sel)][0]
                if st.button("💾 Guardar trazo en este trabajo", type="primary"):
                    usuario = st.session_state.get("username", "")
                    tid = guardar_trazo(mi_taller, id_trabajo, st.session_state.get("trazo_parametros", {}), res, usuario)
                    st.success(f"✅ Trazo guardado (ID {tid}) en trabajo {id_trabajo}.")
            else:
                st.info("No hay trabajos registrados para asociar el trazo.")
    with tab_cnc:
        st.info("⚙️ DXF/SVG próximamente.")
