# trazo.py
import streamlit as st
import math, io, json
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from utils import get_db, get_config_taller, logo_bytes
from trabajos import generar_pdf_trabajo

UNIDAD_FACTOR = {"mm": 1.0, "in": 25.4}

def _a_mm(v, u): return v * UNIDAD_FACTOR[u]

# ─── WARNINGS ───
def _warnings_cono(D, d, H):
    R, r = D/2, d/2
    if R <= r: return []
    ang = math.degrees(math.atan2(abs(R - r), H)) * 2
    w = []
    if ang > 20:
        w.append(f"Ángulo de reducción ≈ {ang:.1f}° (> 20°). Puede causar separación del flujo y pérdida de carga. Se recomienda ≤ 20° (ideal 14°).")
    elif ang > 14:
        w.append(f"Ángulo de reducción ≈ {ang:.1f}° (aceptable, ideal ≤ 14°).")
    return w

def _warnings_codo(R_c, Dn, n_gajos):
    w = []
    if R_c < Dn:
        w.append(f"Radio de codo {R_c:.1f} mm < 1D ({Dn:.1f} mm). Mayor pérdida de carga.")
    if n_gajos < 4:
        w.append(f"Número de gajos {n_gajos} (< 4). Codo muy quebrado; posible turbulencia.")
    return w

# ─── CONO PARALELO ───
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
    sep_int = L_int / N if N > 0 else 0
    gap_ext = 2 * R_sec * math.sin(math.radians(max((360.0 - alpha_deg), 0.0) / 2.0))
    gap_int = 2 * r_sec * math.sin(math.radians(max((360.0 - alpha_deg), 0.0) / 2.0))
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
            cuerda_int = 2 * r_sec * math.sin(dtheta_rad / 2)
            sagita_int = r_sec - math.sqrt(max(r_sec**2 - (cuerda_int / 2) ** 2, 0))
        else:
            cuerda_ext = 0.0; sagita_ext = 0.0
            cuerda_int = 0.0; sagita_int = 0.0
        puntos.append({
            "i": i, "theta_deg": theta_deg,
            "x_ext": x_ext, "y_ext": y_ext,
            "x_int": x_int, "y_int": y_int,
            "cuerda_ext": cuerda_ext, "sagita_ext": sagita_ext,
            "cuerda_int": cuerda_int, "sagita_int": sagita_int,
            "altura_ralla": G
        })
    return {"tipo": "cono_truncado_paralelo",
            "Dn": Dn, "dn": dn, "R": R, "r": r, "G": G, "R_sec": R_sec, "r_sec": r_sec,
            "alpha_deg": alpha_deg, "L_ext": L_ext, "L_int": L_int,
            "sep_ext": sep_ext, "sep_int": sep_int,
            "gap_ext": gap_ext, "gap_int": gap_int,
            "puntos": puntos, "N": N, "unidad": unidad,
            "D": D_mm, "d": d_mm, "H": H_mm,
            "warnings": _warnings_cono(D_mm, d_mm, H_mm)}

# ─── CONO INCLINADO ───
def _calcular_cono_truncado_inclinado(D, d, H, e, ref, N, unidad, modo_incl="angulo", valor_incl=10.0):
    D_mm = _a_mm(D, unidad); d_mm = _a_mm(d, unidad); H_mm = _a_mm(H, unidad); e_mm = _a_mm(e, unidad)
    if ref == "int": Dn, dn = D_mm + e_mm, d_mm + e_mm
    elif ref == "ext": Dn, dn = D_mm - e_mm, d_mm - e_mm
    else: Dn, dn = D_mm, d_mm
    R, r = Dn/2.0, dn/2.0
    if R <= r: return {"error": "El diámetro mayor debe ser mayor que el menor."}
    if modo_incl == "angulo":
        tan_ang = math.tan(math.radians(valor_incl))
    else:
        tan_ang = valor_incl / r if r > 0 else 0.0
    puntos = []
    for i in range(N + 1):
        phi = 2 * math.pi * i / N
        xb = R * math.cos(phi); yb = R * math.sin(phi); zb = 0.0
        xt = r * math.cos(phi); yt = r * math.sin(phi)
        zt = H_mm + tan_ang * xt
        dx = xt - xb; dy = yt - yb; dz = zt - zb
        L_real = math.sqrt(dx*dx + dy*dy + dz*dz)
        puntos.append({"i": i, "phi_deg": math.degrees(phi),
                       "xb": xb, "yb": yb, "zb": zb,
                       "xt": xt, "yt": yt, "zt": zt,
                       "L_real": L_real})
    for i in range(N + 1):
        if i < N:
            p1 = puntos[i]; p2 = puntos[i+1]
            cb = math.sqrt((p2["xb"]-p1["xb"])**2 + (p2["yb"]-p1["yb"])**2)
            ct = math.sqrt((p2["xt"]-p1["xt"])**2 + (p2["yt"]-p1["yt"])**2)
            puntos[i]["cuerda_base"] = cb; puntos[i]["cuerda_boca"] = ct
        else:
            puntos[i]["cuerda_base"] = 0.0; puntos[i]["cuerda_boca"] = 0.0
    return {"tipo": "cono_truncado_inclinado",
            "D": D_mm, "d": d_mm, "H": H_mm, "e": e_mm,
            "Dn": Dn, "dn": dn, "R": R, "r": r,
            "modo_incl": modo_incl, "valor_incl": valor_incl,
            "N": N, "unidad": unidad, "puntos": puntos,
            "warnings": _warnings_cono(D_mm, d_mm, H_mm)}

# ─── CODO DE GAJOS ───
def _calcular_codo(D, e, ref, R_c, theta_deg, n_gajos, N, unidad, radio_tipo="Corto (1D)"):
    D_mm = _a_mm(D, unidad); e_mm = _a_mm(e, unidad)
    R_c_mm = _a_mm(R_c, unidad)
    if ref == "int": Dn = D_mm + e_mm
    elif ref == "ext": Dn = D_mm - e_mm
    else: Dn = D_mm
    if n_gajos < 3: return {"error": "El número de gajos debe ser al menos 3 (2 medios + al menos 1 completo)."}
    theta_g = theta_deg / (n_gajos - 1)
    R_int = R_c_mm - Dn / 2.0
    R_ext = R_c_mm + Dn / 2.0
    puntos = []
    for i in range(N + 1):
        phi = 2 * math.pi * i / N
        y_i = (Dn / 2.0) * math.tan(math.radians(theta_g / 2.0)) * math.cos(phi)
        L_g = R_c_mm * math.radians(theta_g)
        puntos.append({"i": i, "phi_deg": math.degrees(phi), "y_i": y_i, "L_g": L_g})
    for i in range(N + 1):
        if i < N:
            p1 = puntos[i]; p2 = puntos[i+1]
            cuerda = 2 * (Dn/2) * math.sin(math.pi / N)
            puntos[i]["cuerda"] = cuerda
            puntos[i]["L_real"] = math.sqrt(cuerda**2 + (p2["y_i"] - p1["y_i"])**2)
        else:
            puntos[i]["cuerda"] = 0.0; puntos[i]["L_real"] = 0.0
    min_y = min(p["y_i"] for p in puntos)
    offset_y = -min_y if min_y < 0 else 0.0
    for p in puntos:
        p["y_i_pos"] = p["y_i"] + offset_y
    return {"tipo": "codo",
            "D": D_mm, "Dn": Dn, "e": e_mm, "ref": ref,
            "R_c": R_c_mm, "R_int": R_int, "R_ext": R_ext,
            "radio_tipo": radio_tipo,
            "theta_deg": theta_deg, "theta_g": theta_g,
            "n_gajos": n_gajos, "N": N, "unidad": unidad,
            "offset_y": offset_y,
            "puntos": puntos,
            "warnings": _warnings_codo(R_c_mm, Dn, n_gajos)}

# ─── GUARDAR / CARGAR ───
def guardar_trazo(mi_taller, trabajo_id, parametros, resultado, usuario, observaciones=""):
    conn = get_db(); cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO trazos (tenant_id, trabajo_id, tipo_trazo, parametros, resultado, usuario)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
    """, (mi_taller, trabajo_id, parametros.get("tipo","paralelo"), json.dumps(parametros), json.dumps(resultado), usuario))
    tid = cursor.fetchone()[0]
    if observaciones:
        cursor.execute("UPDATE trabajos SET observaciones = %s WHERE id = %s AND tenant_id = %s", (observaciones, trabajo_id, mi_taller))
    conn.commit(); cursor.close()
    return tid

def _cargar_trabajo_y_trazo(mi_taller, trabajo_id):
    conn = get_db(); cursor = conn.cursor()
    cursor.execute("SELECT id, cliente, descripcion, cantidad, fecha_entrega, material_cliente, mano_obra, anticipo, notas, estatus, creado_en, folio, trazador, observaciones FROM trabajos WHERE id=%s AND tenant_id=%s", (trabajo_id, mi_taller))
    t = cursor.fetchone()
    if not t:
        cursor.close(); return None, None, None
    trabajo = {"id": t[0], "cliente": t[1], "descripcion": t[2], "cantidad": t[3], "fecha_entrega": t[4],
               "material_cliente": t[5], "precio": t[6], "anticipo": t[7], "notas": t[8], "estatus": t[9],
               "creado_en": str(t[10]), "folio": t[11], "trazador": t[12] or "", "observaciones": t[13] or ""}
    cursor.execute("SELECT producto, cantidad FROM trabajo_materiales WHERE trabajo_id=%s", (trabajo_id,))
    mats = cursor.fetchall()
    cursor.execute("SELECT resultado FROM trazos WHERE trabajo_id=%s ORDER BY id DESC LIMIT 1", (trabajo_id,))
    tr = cursor.fetchone(); cursor.close()
    trazo_data = None
    if tr and tr[0] is not None:
        try: trazo_data = tr[0] if isinstance(tr[0], dict) else json.loads(tr[0])
        except Exception: trazo_data = None
    return trabajo, mats, trazo_data

def _info_trabajo(mi_taller, trabajo_id):
    conn = get_db(); cursor = conn.cursor()
    cursor.execute("SELECT folio, cliente, descripcion FROM trabajos WHERE id=%s AND tenant_id=%s", (trabajo_id, mi_taller))
    row = cursor.fetchone(); cursor.close()
    return row

# ─── UI ───
def mostrar(mi_taller, tipo_negocio="paileria"):
    st.subheader("🧮 Trazos de Pailería")
    tab_campo, tab_cnc = st.tabs(["📐 Campo", "⚙️ CNC"])
    with tab_campo:
        presel = st.session_state.get("trazo_trabajo_id")
        if presel:
            tinfo = _info_trabajo(mi_taller, presel)
            if tinfo:
                st.info(f"📌 Trabajo seleccionado: **{tinfo[0] or presel}** — {tinfo[1]} | {tinfo[2]}")

        st.info("📌 Nota: Selecciona el tipo de trazo, llena los datos y presiona **Calcular**. "
                "Después podrás guardar el trazo en un trabajo y generar el PDF de 6 hojas "
                "(Copia Cliente, Copia Taller firmada, Operario, Isométrico, Plantilla ½ gajo y Trazo completo). "
                "Si el ángulo de reducción o del ramal excede lo recomendado, aparecerán observaciones técnicas "
                "que se imprimirán en la hoja del cliente.")
        tipo_trazo = st.selectbox("Tipo de trazo", [
            "Cono truncado paralelo",
            "Cono truncado inclinado (boca en X)",
            "Codo (gajos)"
        ], key="tipo_trazo_sel")

        if tipo_trazo == "Cono truncado paralelo":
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
                st.session_state["trazo_parametros"] = {"tipo":"paralelo","D":D,"d":d,"H":H,"e":e,"ref":ref,"N":int(N),"unidad":unidad,"modo":modo,"limite_radio":limite_radio}

        elif tipo_trazo == "Cono truncado inclinado (boca en X)":
            st.markdown("### Cono truncado inclinado (boca menor inclinada en X)")
            with st.form("form_cono_inclinado"):
                col1, col2, col3 = st.columns(3)
                with col1:
                    unidad = st.selectbox("Unidad", ["mm", "in"], key="cono_unidad_inc")
                    D = st.number_input("Diámetro mayor (D)", min_value=0.0, value=1000.0, step=10.0)
                    d = st.number_input("Diámetro menor (d)", min_value=0.0, value=500.0, step=10.0)
                with col2:
                    H = st.number_input("Altura (H)", min_value=0.0, value=800.0, step=10.0)
                    e = st.number_input("Espesor (e)", min_value=0.0, value=6.0, step=0.5)
                    ref = st.selectbox("Referencia", ["int","ext","neutro"], format_func=lambda x: {"int":"Interior (+e)","ext":"Exterior (-e)","neutro":"Neutro"}[x], key="ref_inc")
                with col3:
                    N = st.number_input("Divisiones (N)", min_value=4, value=16, step=1, key="N_inc")
                    modo_incl = st.selectbox("Tipo de inclinación", ["angulo","offset"], format_func=lambda x: {"angulo":"Ángulo (°)","offset":"Offset en X (mm)"}[x])
                    valor_incl = st.number_input("Valor de inclinación", min_value=0.0, value=10.0, step=0.5)
                calcular = st.form_submit_button("🧮 Calcular", type="primary")
            if calcular:
                res = _calcular_cono_truncado_inclinado(D, d, H, e, ref, int(N), unidad, modo_incl, valor_incl)
                if "error" in res: st.error(res["error"]); return
                st.session_state["trazo_resultado"] = res
                st.session_state["trazo_parametros"] = {"tipo":"inclinado","D":D,"d":d,"H":H,"e":e,"ref":ref,"N":int(N),"unidad":unidad,"modo_incl":modo_incl,"valor_incl":valor_incl}

        elif tipo_trazo == "Codo (gajos)":
            st.markdown("### Codo de gajos (tubo cilíndrico)")
            with st.form("form_codo"):
                col1, col2, col3 = st.columns(3)
                with col1:
                    unidad = st.selectbox("Unidad", ["mm", "in"], key="codo_unidad")
                    D = st.number_input("Diámetro (D)", min_value=0.0, value=508.0, step=10.0)
                    e = st.number_input("Espesor (e)", min_value=0.0, value=3.175, step=0.5)
                with col2:
                    ref = st.selectbox("Referencia", ["int","ext","neutro"], format_func=lambda x: {"int":"Interior (+e)","ext":"Exterior (-e)","neutro":"Neutro"}[x], key="codo_ref")
                    radio_tipo = st.selectbox("Radio del codo", ["Corto (1D)", "Largo (1.5D)", "Otro"], key="codo_radio_tipo")
                    if radio_tipo == "Corto (1D)": R_c = D
                    elif radio_tipo == "Largo (1.5D)": R_c = 1.5 * D
                    else: R_c = st.number_input("Radio (R_c)", min_value=0.0, value=D, step=10.0, key="codo_Rc")
                with col3:
                    theta_deg = st.number_input("Ángulo del codo (°)", min_value=1.0, value=90.0, step=5.0)
                    n_gajos = st.number_input("Número de gajos (incluye 2 medios)", min_value=3, value=6, step=1)
                    N = st.number_input("Divisiones por gajo (N)", min_value=4, value=16, step=1)
                calcular = st.form_submit_button("🧮 Calcular", type="primary")
            if calcular:
                res = _calcular_codo(D, e, ref, R_c, theta_deg, int(n_gajos), int(N), unidad, radio_tipo)
                if "error" in res: st.error(res["error"]); return
                st.session_state["trazo_resultado"] = res
                st.session_state["trazo_parametros"] = {"tipo":"codo","D":D,"e":e,"ref":ref,"R_c":R_c,"radio_tipo":radio_tipo,"theta_deg":theta_deg,"n_gajos":int(n_gajos),"N":int(N),"unidad":unidad}

        res = st.session_state.get("trazo_resultado")
        if res:
            for w in res.get("warnings", []):
                st.warning("⚠️ " + w)
            if res.get("tipo") == "cono_truncado_inclinado":
                st.info("Trazo de cono truncado inclinado (plantilla por triangulación).")
                filas = [{"#": p["i"], "φ°": round(p["phi_deg"],2),
                          "L real": round(p["L_real"],2),
                          "C. base": round(p.get("cuerda_base",0),2),
                          "C. boca": round(p.get("cuerda_boca",0),2)} for p in res["puntos"]]
                st.dataframe(filas, use_container_width=True, hide_index=True)
            elif res.get("tipo") == "codo":
                c1,c2,c3,c4 = st.columns(4)
                c1.metric("D neutro", f"{res['Dn']:.2f} mm")
                c2.metric("R codo", f"{res['R_c']:.2f} mm")
                c3.metric("θ gajo", f"{res['theta_g']:.2f}°")
                c4.metric("L gajo", f"{res['puntos'][0]['L_g']:.2f} mm")
                st.caption(f"Radio: {res.get('radio_tipo','')} — R = {res['R_c']:.2f} mm | Offset y = {res.get('offset_y',0):.2f} mm")
                filas = [{"#": p["i"], "φ°": round(p["phi_deg"],2), "y_i": round(p["y_i_pos"],2),
                          "Cuerda": round(p.get("cuerda",0),2), "L real": round(p.get("L_real",0),2)}
                         for p in res["puntos"]]
                st.dataframe(filas, use_container_width=True, hide_index=True)
            else:
                c1,c2,c3,c4 = st.columns(4)
                c1.metric("D neutro", f"{res['Dn']:.2f} mm"); c2.metric("d neutro", f"{res['dn']:.2f} mm")
                c3.metric("G", f"{res['G']:.2f} mm"); c4.metric("α", f"{res['alpha_deg']:.2f}°")
                c5,c6,c7,c8 = st.columns(4)
                c5.metric("R", f"{res['R_sec']:.2f} mm"); c6.metric("r", f"{res['r_sec']:.2f} mm")
                c7.metric("L", f"{res['L_ext']:.2f} mm"); c8.metric("l", f"{res['L_int']:.2f} mm")
                st.info(f"Separación arco mayor: {res['sep_ext']:.2f} mm | arco menor: {res['sep_int']:.2f} mm")
                st.info(f"Cierre (gap) mayor: {res.get('gap_ext',0):.2f} mm | menor: {res.get('gap_int',0):.2f} mm")
                if res["sep_ext"] > 100: st.warning("⚠️ Separación arco mayor > 100 mm. Aumenta N.")
                elif res["sep_ext"] < 25: st.warning("⚠️ Separación arco mayor < 25 mm. Disminuye N.")
                filas = [{"#": p["i"], "θ°": round(p["theta_deg"],3),
                          "X": round(p["x_ext"],2), "Y": round(p["y_ext"],2),
                          "C. mayor": round(p["cuerda_ext"],2), "C. menor": round(p["cuerda_int"],2),
                          "Sag. mayor": round(p["sagita_ext"],2), "Sag. menor": round(p["sagita_int"],2),
                          "Altura": round(p["altura_ralla"],2)} for p in res["puntos"]]
                st.dataframe(filas, use_container_width=True, hide_index=True)

            st.caption("👉 Siguiente paso: escribe las observaciones para el cliente, elige el trabajo y presiona "
                       "**Guardar trazo en este trabajo** o **Imprimir 6 hojas**.")
            obs_cliente = st.text_area("📝 Observaciones para el cliente (opcional)", key="trazo_obs_cliente")

            st.divider()
            st.markdown("### Guardar e imprimir trazo en un trabajo")
            conn = get_db(); cursor = conn.cursor()
            cursor.execute("SELECT id, folio, descripcion FROM trabajos WHERE tenant_id=%s ORDER BY id DESC LIMIT 20", (mi_taller,))
            trabajos = cursor.fetchall(); cursor.close()
            opciones = [(t[0], f"{t[1] or t[0]} - {t[2][:40]}") for t in trabajos] if trabajos else []
            if opciones:
                labels = [o[1] for o in opciones]
                default_idx = 0
                if presel:
                    for idx, o in enumerate(opciones):
                        if o[0] == presel: default_idx = idx; break
                sel = st.selectbox("Trabajo", labels, index=default_idx, key="trazo_trabajo_sel")
                id_trabajo = opciones[labels.index(sel)][0]

                tinfo = _info_trabajo(mi_taller, id_trabajo)
                if tinfo:
                    st.info(f"📌 Trabajo seleccionado: **{tinfo[0] or id_trabajo}** — {tinfo[1]} | {tinfo[2]}")

                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("💾 Guardar trazo en este trabajo", type="primary", key="trazo_btn_guardar"):
                        usuario = st.session_state.get("username", "")
                        tid = guardar_trazo(mi_taller, id_trabajo, st.session_state.get("trazo_parametros", {}), res, usuario, obs_cliente)
                        st.success(f"✅ Trazo guardado (ID {tid}) en trabajo {id_trabajo}.")
                with col_b:
                    if st.button("📄 Imprimir 6 hojas", key="trazo_btn_imprimir"):
                        usuario = st.session_state.get("username", "")
                        guardar_trazo(mi_taller, id_trabajo, st.session_state.get("trazo_parametros", {}), res, usuario, obs_cliente)
                        trabajo, mats, trazo_data = _cargar_trabajo_y_trazo(mi_taller, id_trabajo)
                        if not trabajo:
                            st.error("No se encontró el trabajo.")
                        else:
                            cfg = get_config_taller(mi_taller)
                            pdf = generar_pdf_trabajo(trabajo, mats, mi_taller, config=cfg, logo_img=logo_bytes(mi_taller), trazo_data=trazo_data or res)
                            st.download_button("📄 Descargar PDF (6 hojas)", pdf, f"trabajo_{trabajo.get('folio') or id_trabajo}.pdf", "application/pdf", key="trazo_dl_pdf")
            else:
                st.info("No hay trabajos registrados para asociar el trazo.")
    with tab_cnc:
        st.info("⚙️ DXF/SVG próximamente.")
