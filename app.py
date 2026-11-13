import plotly.express as px
import pandas as pd
import streamlit as st
import sqlite3
from datetime import datetime, timedelta
import io
import yaml
from yaml.loader import SafeLoader
import streamlit_authenticator as stauth
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from barcode import Code128
from barcode.writer import ImageWriter
from reportlab.lib.utils import ImageReader
from pyzbar.pyzbar import decode
from PIL import Image

st.set_page_config(page_title="Taller SaaS", page_icon="🏭", layout="wide")

def get_db():
    conn = sqlite3.connect("almacen.db", check_same_thread=False)
    return conn

conn = get_db()

def init_db():
    conn.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            name TEXT,
            email TEXT,
            password TEXT,
            tenant_id TEXT,
            role TEXT,
            estado TEXT DEFAULT 'Activo'
        )
    """)
    conn.execute("CREATE TABLE IF NOT EXISTS recepciones (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id TEXT, producto TEXT, lote TEXT, cantidad INTEGER, fecha TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS facturas (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id TEXT, cliente TEXT, monto REAL, fecha_emision TEXT, fecha_pago TEXT, estado TEXT)")
    try:
        conn.execute("ALTER TABLE usuarios ADD COLUMN estado TEXT DEFAULT 'Activo'")
    except sqlite3.OperationalError:
        pass
    conn.commit()

init_db()

def registrar_taller(username, name, email, password, taller_nombre):
    hashed_password = stauth.Hasher.hash(password)
    tenant_id = taller_nombre.lower().replace(" ", "_") + "_" + str(int(datetime.now().timestamp()))
    try:
        conn.execute(
            "INSERT INTO usuarios (username, name, email, password, tenant_id, role, estado) VALUES (?, ?, ?, ?, ?, ?, 'Activo')",
            (username, name, email, hashed_password, tenant_id, "admin")
        )
        conn.commit()
        return True, tenant_id
    except sqlite3.IntegrityError:
        return False, "El nombre de usuario ya existe."

def agregar_empleado(username, name, email, password, tenant_id, role):
    hashed_password = stauth.Hasher.hash(password)
    try:
        conn.execute(
            "INSERT INTO usuarios (username, name, email, password, tenant_id, role, estado) VALUES (?, ?, ?, ?, ?, ?, 'Activo')",
            (username, name, email, hashed_password, tenant_id, role)
        )
        conn.commit()
        return True, "Empleado agregado con éxito."
    except sqlite3.IntegrityError:
        return False, "El nombre de usuario ya está en uso."

if not st.session_state.get("authentication_status"):
    st.title("🏭 Bienvenido a Taller SaaS")
    st.caption("La plataforma para gestionar tu taller de submaquila.")
    
    tab_login, tab_registro = st.tabs(["🔑 Iniciar Sesión", "📝 Registrar mi Taller"])
    
    with tab_login:
        with st.form("form_login"):
            username = st.text_input("Usuario")
            password = st.text_input("Contraseña", type="password")
            submit = st.form_submit_button("Entrar")
            
            if submit:
                cursor = conn.execute("SELECT username, name, password, tenant_id, role, estado FROM usuarios WHERE username = ?", (username,))
                user = cursor.fetchone()
                
                if user:
                    if user[5] == "Suspendido":
                        st.error("🚫 Tu cuenta está suspendida. Por favor, contacta a soporte para reactivar tu suscripción.")
                    elif stauth.Hasher.check_pw(password, user[2]):
                        st.session_state["authentication_status"] = True
                        st.session_state["username"] = user[0]
                        st.session_state["name"] = user[1]
                        st.session_state["tenant_id"] = user[3]
                        st.session_state["role"] = user[4]
                        st.rerun()
                    else:
                        st.error("Contraseña incorrecta")
                else:
                    st.error("Usuario no encontrado")

    with tab_registro:
        with st.form("form_registro"):
            st.subheader("Crea tu cuenta de Dueño")
            new_user = st.text_input("Nombre de usuario")
            new_name = st.text_input("Tu nombre completo")
            new_email = st.text_input("Correo electrónico")
            new_taller = st.text_input("Nombre de tu taller")
            new_password = st.text_input("Contraseña", type="password")
            new_password_confirm = st.text_input("Confirma tu contraseña", type="password")
            
            submit_registro = st.form_submit_button("Registrar Taller")
            
            if submit_registro:
                if new_password != new_password_confirm:
                    st.error("Las contraseñas no coinciden.")
                elif len(new_password) < 6:
                    st.error("La contraseña debe tener al menos 6 caracteres.")
                else:
                    exito, mensaje = registrar_taller(new_user, new_name, new_email, new_password, new_taller)
                    if exito:
                        st.success(f"✅ ¡Registro exitoso! Tu taller ha sido creado (ID: {mensaje}). Ya puedes iniciar sesión.")
                    else:
                        st.error(f"❌ {mensaje}")

else:
    username_actual = st.session_state["username"]
    mi_taller = st.session_state["tenant_id"]
    mi_rol = st.session_state["role"]
    
    st.sidebar.write(f'Bienvenido, **{st.session_state["name"]}**')
    st.sidebar.caption(f"Rol: {mi_rol.upper()}")
    
    if st.sidebar.button("Cerrar Sesión"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()
    
    st.markdown("""
    <style>
        .stButton > button { background-color: #2563EB; color: white; border-radius: 8px; }
        .stButton > button:hover { background-color: #1E40AF; color: white; }
        .stTabs [data-baseweb="tab-list"] { gap: 24px; }
        .stTabs [data-baseweb="tab"] { height: 50px; font-size: 18px; }
    </style>
    """, unsafe_allow_html=True)

    def generar_pdf(producto, lote, cantidad):
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        c.setFont("Helvetica-Bold", 24); c.drawString(100, 700, f"Producto: {producto}")
        c.setFont("Helvetica", 16); c.drawString(100, 660, f"Lote: {lote}"); c.drawString(100, 630, f"Cantidad: {cantidad} pzas")
        codigo_texto = f"GC|PT|{producto}|{lote}|{cantidad}"
        mi_codigo = Code128(codigo_texto, writer=ImageWriter())
        buffer_codigo = io.BytesIO(); mi_codigo.write(buffer_codigo); buffer_codigo.seek(0)
        img = ImageReader(buffer_codigo); c.drawImage(img, 100, 450, width=300, height=100)
        c.save(); buffer.seek(0); return buffer

    st.title("📦 Almacén SaaS")
    st.caption(f"Taller: {mi_taller} | Sistema de Gestión Comercial")

    es_super_admin = (username_actual == "jorge")
    
    if es_super_admin:
        tab_dashboard, tab_recibir, tab_ensamble, tab_entregar, tab_inventario, tab_facturacion, tab_historial, tab_empleados, tab_superadmin = st.tabs([
            "🏠 Dashboard", "📥 Recibir", "🛠️ Ensamble", "📤 Entregar", "📦 Inventario", "💵 Facturación", "📊 Historial", "👥 Empleados", "👑 Súper Admin"
        ])
    elif mi_rol == "admin":
        tab_dashboard, tab_recibir, tab_ensamble, tab_entregar, tab_inventario, tab_facturacion, tab_historial, tab_empleados = st.tabs([
            "🏠 Dashboard", "📥 Recibir", "🛠️ Ensamble", "📤 Entregar", "📦 Inventario", "💵 Facturación", "📊 Historial", "👥 Empleados"
        ])
    elif mi_rol == "almacen":
        tab_recibir, tab_ensamble, tab_entregar, tab_inventario, tab_historial = st.tabs([
            "📥 Recibir", "🛠️ Ensamble", "📤 Entregar", "📦 Inventario", "📊 Historial"
        ])
    elif mi_rol == "contador":
        tab_dashboard, tab_facturacion, tab_historial = st.tabs([
            "🏠 Dashboard", "💵 Facturación", "📊 Historial"
        ])

    if mi_rol in ["admin", "contador"]:
        with tab_dashboard:
            st.subheader(f"📊 Resumen General - {mi_taller}")
            st.markdown("Vista rápida del estado de tu taller.")
            por_cobrar = conn.execute("SELECT SUM(monto) FROM facturas WHERE tenant_id = ? AND estado = 'Pendiente'", (mi_taller,)).fetchone()[0] or 0.0
            cobrado = conn.execute("SELECT SUM(monto) FROM facturas WHERE tenant_id = ? AND estado = 'Pagada'", (mi_taller,)).fetchone()[0] or 0.0
            inventario_total = conn.execute("SELECT SUM(cantidad) FROM recepciones WHERE tenant_id = ?", (mi_taller,)).fetchone()[0] or 0
            datos_grafica = conn.execute("SELECT substr(fecha_emision, 1, 7) as mes, SUM(monto) FROM facturas WHERE tenant_id = ? AND estado = 'Pagada' GROUP BY mes ORDER BY mes ASC LIMIT 6", (mi_taller,)).fetchall()
            
            col_kpi1, col_kpi2, col_kpi3 = st.columns(3)
            with col_kpi1: st.metric(label="💵 Por Cobrar", value=f"${por_cobrar:,.2f}", delta="Facturas Pendientes", delta_color="inverse")
            with col_kpi2: st.metric(label="✅ Cobrado", value=f"${cobrado:,.2f}", delta="Facturas Pagadas", delta_color="normal")
            with col_kpi3: st.metric(label="📦 Piezas en Almacén", value=f"{inventario_total:,}", delta="Inventario Actual", delta_color="off")

            st.divider()
            st.markdown("### 📈 Tendencia de Ingresos")
            if datos_grafica:
                meses = [d[0] for d in datos_grafica]; montos = [d[1] for d in datos_grafica]
                fig = px.bar(x=meses, y=montos, text=montos, color_discrete_sequence=["#2563EB"])
                fig.update_traces(texttemplate='$%{text:,.0f}', textposition='outside', width=0.4)
                fig.update_layout(xaxis_title="Mes", yaxis_title="Monto ($)", showlegend=False, height=350, xaxis_type='category')
                st.plotly_chart(fig, use_container_width=True)
            else: st.info("Aún no hay ingresos registrados.")

    if mi_rol in ["admin", "almacen"]:
        with tab_recibir:
            st.subheader("Entrada de Materia Prima")
            metodo_escaneo = st.radio("Elige el método de entrada:", ["⌨️ Manual / Lector USB", "📷 Usar Cámara"], horizontal=True)
            col1, col2 = st.columns(2)
            
            if metodo_escaneo == "⌨️ Manual / Lector USB":
                with col1:
                    st.markdown("### Escanear Código")
                    codigo = st.text_input("Escanea aquí", placeholder="GC|MP|H-200|L-001|500", label_visibility="collapsed", key="scan_recibir")
                    if codigo:
                        partes = codigo.split("|")
                        if len(partes) == 5 and partes[0] == "GC":
                            producto, lote = partes[2], partes[3]
                            cantidad = int(partes[4]) if partes[4].isdigit() else 0
                            st.success(f"✅ {producto} | Lote: {lote} | {cantidad} pzas")
                            if st.button("💾 Confirmar Entrada", type="primary", key="btn_confirm_scan"):
                                conn.execute("INSERT INTO recepciones (tenant_id, producto, lote, cantidad, fecha) VALUES (?,?,?,?,?)", (mi_taller, producto, lote, cantidad, datetime.now().isoformat()))
                                conn.commit(); st.success("✅ Guardado"); st.balloons()
                                pdf = generar_pdf(producto, lote, cantidad)
                                st.download_button("🖨️ Descargar Etiqueta PDF", pdf, f"etiqueta_{lote}.pdf", "application/pdf")
                        else: st.error("❌ Formato no válido")
                with col2:
                    st.markdown("### Recepción Manual")
                    with st.form("form_manual", clear_on_submit=True):
                        prod_m = st.text_input("Producto", key="prod_m")
                        lote_m = st.text_input("Lote", key="lote_m")
                        cant_m = st.number_input("Cantidad", min_value=1, value=100, key="cant_m")
                        guardar_manual = st.form_submit_button("💾 Guardar Manual", type="primary")
                    if guardar_manual and prod_m and lote_m:
                        conn.execute("INSERT INTO recepciones (tenant_id, producto, lote, cantidad, fecha) VALUES (?,?,?,?,?)", (mi_taller, prod_m, lote_m, cant_m, datetime.now().isoformat()))
                        conn.commit(); st.success("✅ Guardado"); st.balloons()
            else:
                with col1:
                    st.markdown("### Apunta la cámara al código")
                    foto = st.camera_input("Toma una foto del código de barras", key="camera_scan")
                    if foto is not None:
                        pil_image = Image.open(foto)
                        codigos = decode(pil_image)
                        if codigos:
                            codigo = codigos[0].data.decode("utf-8")
                            partes = codigo.split("|")
                            if len(partes) == 5 and partes[0] == "GC":
                                producto, lote = partes[2], partes[3]
                                cantidad = int(partes[4]) if partes[4].isdigit() else 0
                                st.success(f"✅ Código detectado: {producto} | Lote: {lote} | {cantidad} pzas")
                                if st.button("💾 Confirmar Entrada desde Cámara", type="primary", key="btn_confirm_cam"):
                                    conn.execute("INSERT INTO recepciones (tenant_id, producto, lote, cantidad, fecha) VALUES (?,?,?,?,?)", (mi_taller, producto, lote, cantidad, datetime.now().isoformat()))
                                    conn.commit(); st.success("✅ Guardado"); st.balloons()
                                    pdf = generar_pdf(producto, lote, cantidad)
                                    st.download_button("🖨️ Descargar Etiqueta PDF", pdf, f"etiqueta_{lote}.pdf", "application/pdf")
                            else:
                                st.warning("⚠️ Código escaneado no tiene el formato esperado (GC|MP|...).")
                        else:
                            st.info("🔍 No se detectó ningún código en la foto. Intenta acercar más la cámara.")
                with col2:
                    st.markdown("### Recepción Manual")
                    with st.form("form_manual_cam", clear_on_submit=True):
                        prod_m = st.text_input("Producto", key="prod_m_cam")
                        lote_m = st.text_input("Lote", key="lote_m_cam")
                        cant_m = st.number_input("Cantidad", min_value=1, value=100, key="cant_m_cam")
                        guardar_manual = st.form_submit_button("💾 Guardar Manual", type="primary")
                    if guardar_manual and prod_m and lote_m:
                        conn.execute("INSERT INTO recepciones (tenant_id, producto, lote, cantidad, fecha) VALUES (?,?,?,?,?)", (mi_taller, prod_m, lote_m, cant_m, datetime.now().isoformat()))
                        conn.commit(); st.success("✅ Guardado"); st.balloons()

    if mi_rol in ["admin", "almacen"]:
        with tab_ensamble:
            st.subheader("🛠️ Ensamble de Producto")
            with st.form("form_ensamble", clear_on_submit=True):
                col_h, col_t = st.columns(2)
                with col_h: housing_codigo = st.text_input("Escanear Housing", placeholder="GC|MP|Housing|L-001|...")
                with col_t: tubo_codigo = st.text_input("Escanear Tubo", placeholder="GC|MP|Tubo|L-002|...")
                cant_armar = st.number_input("¿Cuántos ensambles vas a armar?", min_value=1, value=1)
                lote_pt = st.text_input("Lote del Producto Terminado", placeholder="Ej. PT-2026-001")
                armar = st.form_submit_button("🛠️ Realizar Ensamble", type="primary")

            if armar and housing_codigo and tubo_codigo and lote_pt:
                partes_h = housing_codigo.split("|"); partes_t = tubo_codigo.split("|")
                if len(partes_h) == 5 and len(partes_t) == 5:
                    h_prod, h_lote = partes_h[2], partes_h[3]; t_prod, t_lote = partes_t[2], partes_t[3]
                    stock_h = conn.execute("SELECT SUM(cantidad) FROM recepciones WHERE tenant_id = ? AND producto = ? AND lote = ?", (mi_taller, h_prod, h_lote)).fetchone()[0] or 0
                    stock_t = conn.execute("SELECT SUM(cantidad) FROM recepciones WHERE tenant_id = ? AND producto = ? AND lote = ?", (mi_taller, t_prod, t_lote)).fetchone()[0] or 0
                    if stock_h < cant_armar or stock_t < cant_armar:
                        st.error(f"❌ Materia prima insuficiente. Housing: {stock_h}, Tubo: {stock_t}.")
                    else:
                        conn.execute("INSERT INTO recepciones (tenant_id, producto, lote, cantidad, fecha) VALUES (?,?,?,?,?)", (mi_taller, h_prod, h_lote, -cant_armar, datetime.now().isoformat()))
                        conn.execute("INSERT INTO recepciones (tenant_id, producto, lote, cantidad, fecha) VALUES (?,?,?,?,?)", (mi_taller, t_prod, t_lote, -cant_armar, datetime.now().isoformat()))
                        nombre_pt = f"{h_prod} + {t_prod}"
                        conn.execute("INSERT INTO recepciones (tenant_id, producto, lote, cantidad, fecha) VALUES (?,?,?,?,?)", (mi_taller, nombre_pt, lote_pt, cant_armar, datetime.now().isoformat()))
                        conn.commit(); st.success(f"✅ Ensamble completado: {cant_armar} pzas de {nombre_pt}"); st.balloons()
                else: st.error("❌ Códigos no válidos")

    if mi_rol in ["admin", "almacen"]:
        with tab_entregar:
            st.subheader("📤 Salida de Producto Terminado")
            with st.form("form_entregar", clear_on_submit=True):
                col_entrega, col_cliente = st.columns(2)
                with col_cliente:
                    cliente = st.text_input("Cliente que recibe", placeholder="Ej. HALDEX")
                    precio_unitario = st.number_input("Precio por pieza ($)", min_value=0.0, value=10.0, step=1.0)
                with col_entrega:
                    codigo_entrega = st.text_input("Escanear código de producto", placeholder="GC|PT|Housing + Tubo|L-001|100")
                buscar = st.form_submit_button("🔍 Verificar y Entregar", type="primary")

            if buscar and codigo_entrega and cliente:
                partes_entrega = codigo_entrega.split("|")
                if len(partes_entrega) == 5 and partes_entrega[0] == "GC":
                    prod_ent = partes_entrega[2]; lote_ent = partes_entrega[3]
                    cant_ent = int(partes_entrega[4]) if partes_entrega[4].isdigit() else 0
                    stock_actual = conn.execute("SELECT SUM(cantidad) FROM recepciones WHERE tenant_id = ? AND producto = ? AND lote = ?", (mi_taller, prod_ent, lote_ent)).fetchone()[0] or 0
                    if stock_actual < cant_ent:
                        st.error(f"❌ Stock insuficiente. Disponible: {stock_actual} pzas.")
                    else:
                        conn.execute("INSERT INTO recepciones (tenant_id, producto, lote, cantidad, fecha) VALUES (?,?,?,?,?)", (mi_taller, prod_ent, lote_ent, -cant_ent, datetime.now().isoformat()))
                        total_factura = cant_ent * precio_unitario
                        hoy = datetime.now(); fecha_venc = hoy + timedelta(days=40)
                        conn.execute("INSERT INTO facturas (tenant_id, cliente, monto, fecha_emision, fecha_pago, estado) VALUES (?,?,?,?,?,?)", (mi_taller, cliente, total_factura, hoy.strftime("%Y-%m-%d"), fecha_venc.strftime("%Y-%m-%d"), "Pendiente"))
                        conn.commit(); st.success(f"✅ Entrega registrada: {cant_ent} pzas a {cliente}.")
                        st.info(f"💵 Se generó una factura automática por **${total_factura:,.2f}**."); st.balloons()
                else: st.error("❌ Formato de código no válido.")

    if mi_rol in ["admin", "almacen"]:
        with tab_inventario:
            st.subheader("📦 Inventario Actual")
            filas = conn.execute("SELECT producto, lote, SUM(cantidad) as total FROM recepciones WHERE tenant_id = ? GROUP BY producto, lote", (mi_taller,)).fetchall()
            if filas: st.dataframe(filas, column_config={0: "Producto", 1: "Lote", 2: "Cantidad"}, use_container_width=True, hide_index=True)
            else: st.caption("El inventario está vacío.")

    if mi_rol in ["admin", "contador"]:
        with tab_facturacion:
            st.subheader("💵 Facturación y Cobranza")
            st.markdown("### Emitir nueva factura")
            with st.form("form_factura", clear_on_submit=True):
                col_fac1, col_fac2 = st.columns(2)
                with col_fac1:
                    cliente_fac = st.text_input("Cliente", placeholder="Ej. HALDEX")
                    monto_fac = st.number_input("Monto ($)", min_value=0.0, value=1000.0, step=100.0)
                with col_fac2:
                    dias_credito = st.number_input("Días de crédito", min_value=1, value=40)
                emitir = st.form_submit_button("💾 Emitir Factura", type="primary")
                if emitir and cliente_fac:
                    hoy = datetime.now(); fecha_vencimiento = hoy + timedelta(days=dias_credito)
                    conn.execute("INSERT INTO facturas (tenant_id, cliente, monto, fecha_emision, fecha_pago, estado) VALUES (?,?,?,?,?,?)", (mi_taller, cliente_fac, monto_fac, hoy.strftime("%Y-%m-%d"), fecha_vencimiento.strftime("%Y-%m-%d"), "Pendiente"))
                    conn.commit(); st.success(f"✅ Factura de ${monto_fac} emitida. Vence el {fecha_vencimiento.strftime('%d/%m/%Y')}."); st.balloons()
            
            st.divider()
            st.markdown("### Facturas del taller")
            facturas = conn.execute("SELECT id, cliente, monto, fecha_emision, fecha_pago, estado FROM facturas WHERE tenant_id = ? ORDER BY id DESC", (mi_taller,)).fetchall()
            
            if facturas:
                lista_facturas = [{"ID": f[0], "Cliente": f[1], "Monto": f"${f[2]:,.2f}", "Emisión": f[3], "Vencimiento": f[4], "Estado": "🟢 Pagada" if f[5] == "Pagada" else "🟡 Pendiente"} for f in facturas]
                st.dataframe(lista_facturas, use_container_width=True, hide_index=True)
                st.markdown("#### Marcar factura como pagada")
                with st.form("form_pago"):
                    id_factura = st.number_input("ID de la factura", min_value=1, step=1)
                    pagar = st.form_submit_button("✅ Marcar como Pagada")
                    if pagar:
                        conn.execute("UPDATE facturas SET estado = 'Pagada' WHERE id = ? AND tenant_id = ?", (id_factura, mi_taller))
                        conn.commit(); st.success("✅ Factura marcada como pagada."); st.rerun()
            else: st.caption("Aún no hay facturas registradas.")

    with tab_historial:
        st.subheader("📊 Últimos Movimientos")
        filas = conn.execute("SELECT producto, lote, cantidad, fecha FROM recepciones WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (mi_taller,)).fetchall()
        if filas:
            for prod, lote, cant, fecha in filas:
                hora = fecha[11:19]
                if cant > 0: st.text(f"📥 ENTRADA: {hora}  ·  {prod} (Lote {lote})  ·  +{cant} pzas")
                else: st.text(f"📤 SALIDA:  {hora}  ·  {prod} (Lote {lote})  ·  {cant} pzas")
        else: st.caption("Aún no hay movimientos.")

    if mi_rol == "admin":
        with tab_empleados:
            st.subheader("👥 Gestión de Empleados")
            st.caption("Agrega a tu almacenista o contador. Ellos entrarán al sistema con el mismo taller que tú, pero con permisos limitados.")
            
            with st.form("form_empleado", clear_on_submit=True):
                col_emp1, col_emp2 = st.columns(2)
                with col_emp1:
                    emp_user = st.text_input("Nombre de usuario del empleado")
                    emp_name = st.text_input("Nombre completo")
                    emp_email = st.text_input("Correo")
                with col_emp2:
                    emp_pass = st.text_input("Contraseña temporal", type="password")
                    emp_role = st.selectbox("Rol del empleado", ["almacen", "contador"])
                
                agregar = st.form_submit_button("➕ Agregar Empleado", type="primary")
                
                if agregar:
                    if emp_user and emp_name and emp_pass:
                        exito, mensaje = agregar_empleado(emp_user, emp_name, emp_email, emp_pass, mi_taller, emp_role)
                        if exito:
                            st.success(f"✅ {mensaje}")
                        else:
                            st.error(f"❌ {mensaje}")
                    else:
                        st.warning("⚠️ Llena todos los campos obligatorios.")

            st.divider()
            st.markdown("### Empleados actuales de tu taller")
            empleados = conn.execute("SELECT username, name, role FROM usuarios WHERE tenant_id = ? AND role != 'admin'", (mi_taller,)).fetchall()
            
            if empleados:
                for emp in empleados:
                    st.text(f"👤 {emp[1]} ({emp[0]}) - Rol: {emp[2].upper()}")
            else:
                st.caption("Aún no has agregado empleados.")

    if es_super_admin:
        with tab_superadmin:
            st.subheader("👑 Panel de Súper Administrador")
            st.caption("Control de suscripciones de todos los talleres.")
            
            clientes = conn.execute("SELECT id, username, name, email, tenant_id, estado FROM usuarios WHERE role = 'admin'").fetchall()
            
            if clientes:
                st.markdown("### Lista de Talleres Registrados")
                for c in clientes:
                    col_info, col_accion = st.columns([3, 1])
                    with col_info:
                        estado_color = "🟢" if c[5] == "Activo" else "🔴"
                        st.markdown(f"**{c[2]}** ({c[1]}) - Taller: `{c[4]}` | Estado: {estado_color} {c[5]}")
                    with col_accion:
                        if c[5] == "Activo":
                            if st.button(f"Suspender", key=f"susp_{c[0]}"):
                                conn.execute("UPDATE usuarios SET estado = 'Suspendido' WHERE id = ?", (c[0],))
                                conn.commit()
                                st.success(f"Taller {c[1]} suspendido.")
                                st.rerun()
                        else:
                            if st.button(f"Reactivar", key=f"act_{c[0]}"):
                                conn.execute("UPDATE usuarios SET estado = 'Activo' WHERE id = ?", (c[0],))
                                conn.commit()
                                st.success(f"Taller {c[1]} reactivado.")
                                st.rerun()
            else:
                st.info("No hay talleres registrados aún.")