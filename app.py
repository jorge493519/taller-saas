import streamlit as st
import sqlite3
from datetime import datetime, timedelta
import yaml
from yaml.loader import SafeLoader
import streamlit_authenticator as stauth
import secrets

# Importamos TODOS nuestros módulos
import utils
import recibos
import ensamble
import inventario
import entregar
import dashboard
import facturacion
import historial
import admin
import ordenes
import trabajos
import config
import trazo

st.set_page_config(page_title="Taller SaaS", page_icon="🏭", layout="wide")

# Conexión centralizada a la base de datos (ahora apunta a Supabase)
conn = utils.get_db()

# ─── LOGIN Y REGISTRO ───
with open('auth_config.yaml') as file:
    config_yaml = yaml.load(file, Loader=SafeLoader)

TIPOS_NEGOCIO = {
    "taller":    "🏭 Taller de submaquila / CNC / soldadura industrial",
    "herreria":  "🔨 Herrería (rejas, puertas, ventanas, obra)",
    "paileria":  "🛠️ Pailería (lámina, ductos, tanques, trazos)",
    "imprenta":  "🖨️ Imprenta / Corte láser / Bordados",
    "mecanico":  "🔧 Taller mecánico (carros / motos)",
    "otro":      "📦 Otro"
}

def generar_clave():
    """Genera una clave tipo TALLER-XXXX-XXXX"""
    parte1 = secrets.token_hex(2).upper()
    parte2 = secrets.token_hex(2).upper()
    return f"TALLER-{parte1}-{parte2}"

def registrar_taller(username, name, email, password, taller_nombre, clave_acceso):
    hashed_password = stauth.Hasher.hash(password)
    tenant_id = taller_nombre.lower().replace(" ", "_") + "_" + str(int(datetime.now().timestamp()))
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, estado, fecha_expiracion, tipo_negocio FROM claves_acceso
            WHERE clave = %s
        """, (clave_acceso.strip().upper(),))
        clave_row = cursor.fetchone()
        if not clave_row:
            cursor.close()
            return False, "Clave de acceso inválida.", None
        if clave_row[1] != "disponible":
            cursor.close()
            return False, f"Esta clave ya fue usada o no está disponible (estado: {clave_row[1]}).", None
        if clave_row[2] is not None and clave_row[2] < datetime.now():
            cursor.close()
            return False, "Esta clave de acceso expiró.", None

        tipo_negocio = clave_row[3] if clave_row[3] else "herreria"

        cursor.execute(
            "INSERT INTO usuarios (username, name, email, password, tenant_id, role, estado, tipo_negocio) VALUES (%s, %s, %s, %s, %s, %s, 'Activo', %s)",
            (username, name, email, hashed_password, tenant_id, "admin", tipo_negocio)
        )
        cursor.execute("""
            UPDATE claves_acceso
            SET estado = 'usada', tenant_id = %s, fecha_uso = NOW()
            WHERE id = %s
        """, (tenant_id, clave_row[0]))
        conn.commit()
        cursor.close()
        return True, tenant_id, {"username": username, "name": name, "tenant_id": tenant_id, "role": "admin", "tipo_negocio": tipo_negocio}
    except Exception as e:
        conn.rollback()
        return False, f"Error: {e}", None

def agregar_empleado(username, name, email, password, tenant_id, role):
    hashed_password = stauth.Hasher.hash(password)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO usuarios (username, name, email, password, tenant_id, role, estado) VALUES (%s, %s, %s, %s, %s, %s, 'Activo')",
            (username, name, email, hashed_password, tenant_id, role)
        )
        conn.commit()
        cursor.close()
        return True, "Empleado agregado con éxito."
    except Exception as e:
        conn.rollback()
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
                cursor = conn.cursor()
                cursor.execute("SELECT username, name, password, tenant_id, role, estado, tipo_negocio FROM usuarios WHERE username = %s", (username,))
                user = cursor.fetchone()
                cursor.close()
                if user:
                    if user[5] == "Suspendido": st.error("🚫 Tu cuenta está suspendida.")
                    elif stauth.Hasher.check_pw(password, user[2]):
                        st.session_state["authentication_status"] = True
                        st.session_state["username"] = user[0]
                        st.session_state["name"] = user[1]
                        st.session_state["tenant_id"] = user[3]
                        st.session_state["role"] = user[4]
                        st.session_state["tipo_negocio"] = user[6] if user[6] else "taller"
                        st.session_state["modo_soporte"] = False
                        st.rerun()
                    else: st.error("Contraseña incorrecta")
                else: st.error("Usuario no encontrado")

    with tab_registro:
        with st.form("form_registro"):
            st.subheader("Crea tu cuenta de Dueño")
            st.caption("Solicita tu clave de acceso por WhatsApp. Es obligatoria para registrarte.")
            clave_input = st.text_input("🔑 Clave de acceso (ej. TALLER-AB12-CD34)")
            new_user = st.text_input("Nombre de usuario")
            new_name = st.text_input("Tu nombre completo")
            new_email = st.text_input("Correo electrónico")
            new_taller = st.text_input("Nombre de tu taller")
            new_password = st.text_input("Contraseña", type="password")
            new_password_confirm = st.text_input("Confirma tu contraseña", type="password")
            submit_registro = st.form_submit_button("Registrar Taller")
            if submit_registro:
                if not clave_input:
                    st.error("❌ Debes ingresar una clave de acceso.")
                elif new_password != new_password_confirm: st.error("Las contraseñas no coinciden.")
                elif len(new_password) < 6: st.error("La contraseña debe tener al menos 6 caracteres.")
                else:
                    exito, mensaje, datos = registrar_taller(new_user, new_name, new_email, new_password, new_taller, clave_input)
                    if exito:
                        st.success("✅ ¡Registro exitoso! Entrando a tu panel...")
                        st.session_state["authentication_status"] = True
                        st.session_state["username"] = datos["username"]
                        st.session_state["name"] = datos["name"]
                        st.session_state["tenant_id"] = datos["tenant_id"]
                        st.session_state["role"] = datos["role"]
                        st.session_state["tipo_negocio"] = datos["tipo_negocio"]
                        st.session_state["modo_soporte"] = False
                        st.rerun()
                    else:
                        st.error(f"❌ {mensaje}")

else:
    username_actual = st.session_state["username"]
    mi_taller = st.session_state["tenant_id"]
    mi_rol = st.session_state["role"]
    tipo_negocio = st.session_state.get("tipo_negocio", "taller")
    
    # ─── MODO SOPORTE ───
    modo_soporte = st.session_state.get("modo_soporte", False)
    if modo_soporte:
        st.sidebar.warning("⚠️ MODO SOPORTE ACTIVADO")
        st.sidebar.info(f"Viendo taller: {mi_taller}")
        if st.sidebar.button("🚪 Salir del Modo Soporte"):
            st.session_state["tenant_id"] = st.session_state.get("tenant_original", mi_taller)
            st.session_state["modo_soporte"] = False
            st.rerun()
    
    st.sidebar.write(f'Bienvenido, **{st.session_state["name"]}**')
    st.sidebar.caption(f"Rol: {mi_rol.upper()}")
    st.sidebar.caption(f"Negocio: {tipo_negocio.upper()}")
    if st.sidebar.button("Cerrar Sesión"):
        for key in list(st.session_state.keys()): del st.session_state[key]
        st.rerun()
    
    st.markdown("""
    <style>
        .stButton > button { background-color: #2563EB; color: white; border-radius: 8px; }
        .stButton > button:hover { background-color: #1E40AF; color: white; }
        .stTabs [data-baseweb="tab-list"] { gap: 24px; }
        .stTabs [data-baseweb="tab"] { height: 50px; font-size: 18px; }
    </style>
    """, unsafe_allow_html=True)

    st.title("📦 Almacén SaaS")
    st.caption(f"Taller: {mi_taller} | Sistema de Gestión Comercial")

    es_super_admin = (username_actual == "jorge")
    
    # ─── PESTAÑAS DINÁMICAS ───
    tabs = {}
    if es_super_admin:
        tabs = dict(zip(["superadmin", "claves"], st.tabs(["👑 Súper Admin", "🔑 Claves de acceso"])))
        with tabs["superadmin"]:
            st.subheader("👑 Panel de Súper Administrador")
            st.caption("Control de suscripciones de todos los talleres.")
            cursor = conn.cursor()
            cursor.execute("SELECT id, username, name, email, tenant_id, estado FROM usuarios WHERE role = 'admin' AND tenant_id != %s", (mi_taller,))
            clientes = cursor.fetchall()
            cursor.close()
            
            if clientes:
                for c in clientes:
                    col_info, col_accion = st.columns([3, 1])
                    with col_info:
                        estado_color = "🟢" if c[5] == "Activo" else "🔴"
                        st.markdown(f"**{c[2]}** ({c[1]}) - Taller: `{c[4]}` | Estado: {estado_color} {c[5]}")
                    with col_accion:
                        if st.button("👁️ Ver como", key=f"ver_{c[0]}"):
                            st.session_state["tenant_original"] = mi_taller
                            st.session_state["tenant_id"] = c[4]
                            st.session_state["modo_soporte"] = True
                            st.rerun()
                        if c[5] == "Activo":
                            if st.button(f"Suspender", key=f"susp_{c[0]}"):
                                cursor = conn.cursor()
                                cursor.execute("UPDATE usuarios SET estado = 'Suspendido' WHERE id = %s", (c[0],))
                                conn.commit()
                                cursor.close()
                                st.success(f"Suspendido."); st.rerun()
                        else:
                            if st.button(f"Reactivar", key=f"act_{c[0]}"):
                                cursor = conn.cursor()
                                cursor.execute("UPDATE usuarios SET estado = 'Activo' WHERE id = %s", (c[0],))
                                conn.commit()
                                cursor.close()
                                st.success(f"Reactivado."); st.rerun()
            else:
                st.info("No hay otros talleres registrados aún.")

        with tabs["claves"]:
            st.subheader("🔑 Gestión de Claves de Acceso")
            st.caption("Genera claves y envíalas por WhatsApp. El cliente las usa para registrarse. El tipo de negocio lo define la clave.")

            with st.form("form_gen_clave", clear_on_submit=True):
                col_g1, col_g2, col_g3, col_g4 = st.columns([2, 2, 2, 1])
                with col_g1:
                    canal = st.selectbox("Canal", ["directo", "el_polaco", "otro"])
                with col_g2:
                    tipo_clave = st.selectbox(
                        "Tipo de negocio de esta clave",
                        list(TIPOS_NEGOCIO.keys()),
                        format_func=lambda x: TIPOS_NEGOCIO[x]
                    )
                with col_g3:
                    notas = st.text_input("Notas (opcional)")
                with col_g4:
                    dias_exp = st.number_input("Días exp.", min_value=0, value=0, step=1,
                                               help="0 = sin expiración")
                gen = st.form_submit_button("➕ Generar clave", type="primary")
                if gen:
                    nueva_clave = generar_clave()
                    fecha_exp = (datetime.now() + timedelta(days=int(dias_exp))) if dias_exp > 0 else None
                    try:
                        cursor = conn.cursor()
                        cursor.execute("""
                            INSERT INTO claves_acceso (clave, estado, canal, notas, tipo_negocio, fecha_expiracion)
                            VALUES (%s, 'disponible', %s, %s, %s, %s)
                        """, (nueva_clave, canal, notas, tipo_clave, fecha_exp))
                        conn.commit()
                        cursor.close()
                        st.success(f"✅ Clave generada para {TIPOS_NEGOCIO[tipo_clave]}:")
                        st.code(nueva_clave)
                    except Exception as e:
                        conn.rollback()
                        st.error(f"❌ Error: {e}")

            st.markdown("### Claves actuales")
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, clave, estado, tenant_id, canal, notas, tipo_negocio, fecha_creacion, fecha_expiracion, fecha_uso
                FROM claves_acceso ORDER BY id DESC LIMIT 100
            """)
            claves = cursor.fetchall()
            cursor.close()
            if claves:
                for c in claves:
                    estado_icon = "🟢" if c[2] == "disponible" else ("🔴" if c[2] == "usada" else "⚪")
                    tipo_label = TIPOS_NEGOCIO.get(c[6] or "herreria", c[6])
                    st.markdown(
                        f"{estado_icon} **`{c[1]}`** | Estado: {c[2]} | Tipo: {tipo_label} | Canal: {c[4] or '-'} | "
                        f"Tenant: `{c[3] or '-'}` | Notas: {c[5] or '-'} | Creada: {str(c[7])[:16]}"
                        + (f" | Expira: {str(c[8])[:16]}" if c[8] else "")
                        + (f" | Usada: {str(c[9])[:16]}" if c[9] else "")
                    )
                    if c[2] == "disponible":
                        if st.button("🗑️ Eliminar", key=f"del_clave_{c[0]}"):
                            cur2 = conn.cursor()
                            cur2.execute("DELETE FROM claves_acceso WHERE id = %s", (c[0],))
                            conn.commit(); cur2.close(); st.rerun()
            else:
                st.info("Aún no has generado claves.")
    else:
        # Cargamos catálogos por defecto (globales + propios)
        cursor = conn.cursor()
        cursor.execute("SELECT nombre FROM catalogo_clientes WHERE tenant_id = %s", (mi_taller,))
        clientes_db = cursor.fetchall()
        lista_clientes = [c[0] for c in clientes_db] if clientes_db else ["Configura tus clientes en Catálogos"]
        
        cursor.execute("""
            SELECT nombre, tipo FROM catalogo_productos 
            WHERE (tenant_id = %s OR (es_global = TRUE AND tipo_negocio = %s))
            ORDER BY es_global DESC, nombre
        """, (mi_taller, tipo_negocio))
        productos_db = cursor.fetchall()
        lista_productos_mp = [p[0] for p in productos_db if p[1] == 'MP'] if productos_db else ["Configura tus productos en Catálogos"]
        cursor.close()

        # Pestañas según tipo de negocio y rol
        if tipo_negocio == "taller":
            if mi_rol == "admin":
                tabs = dict(zip(
                    ["dashboard","recibir","ordenes","ensamble","entregar","inventario","facturacion","historial","empleados","catalogos","correcciones","config"],
                    st.tabs(["🏠 Dashboard","📥 Recibir","🧾 Órdenes","🛠️ Ensamble","📤 Entregar","📦 Inventario","💵 Facturación","📊 Historial","👥 Empleados","📋 Catálogos","🛠️ Correcciones","⚙️ Configuración"])
                ))
            elif mi_rol == "almacen":
                tabs = dict(zip(
                    ["recibir","ordenes","ensamble","entregar","inventario","historial"],
                    st.tabs(["📥 Recibir","🧾 Órdenes","🛠️ Ensamble","📤 Entregar","📦 Inventario","📊 Historial"])
                ))
            elif mi_rol in ["contador", "calidad"]:
                tabs = dict(zip(
                    ["dashboard","facturacion","historial"],
                    st.tabs(["🏠 Dashboard","💵 Facturación","📊 Historial"])
                ))
        else:
            # Modo Oficio (herreria, paileria, imprenta, mecanico, otro)
            if mi_rol == "admin":
                if tipo_negocio == "paileria":
                    tabs = dict(zip(
                        ["dashboard","trabajos","recibir","inventario","trazos","facturacion","historial","empleados","catalogos","config"],
                        st.tabs(["🏠 Dashboard","📝 Trabajos","📥 Recibir","📦 Inventario","🧮 Trazos","💵 Facturación","📊 Historial","👥 Empleados","📋 Catálogos","⚙️ Configuración"])
                    ))
                else:
                    tabs = dict(zip(
                        ["dashboard","trabajos","recibir","inventario","facturacion","historial","empleados","catalogos","config"],
                        st.tabs(["🏠 Dashboard","📝 Trabajos","📥 Recibir","📦 Inventario","💵 Facturación","📊 Historial","👥 Empleados","📋 Catálogos","⚙️ Configuración"])
                    ))
            elif mi_rol == "almacen":
                tabs = dict(zip(
                    ["trabajos","recibir","inventario","historial"],
                    st.tabs(["📝 Trabajos","📥 Recibir","📦 Inventario","📊 Historial"])
                ))
            elif mi_rol in ["disenador", "trazador", "roladero", "operador_plasma", "operador", "soldador", "mecanico"]:
                if tipo_negocio == "paileria" and mi_rol in ["trazador", "roladero", "operador_plasma"]:
                    tabs = dict(zip(
                        ["trabajos","inventario","trazos","historial"],
                        st.tabs(["📝 Trabajos","📦 Inventario","🧮 Trazos","📊 Historial"])
                    ))
                else:
                    tabs = dict(zip(
                        ["trabajos","inventario","historial"],
                        st.tabs(["📝 Trabajos","📦 Inventario","📊 Historial"])
                    ))
            elif mi_rol in ["contador", "calidad"]:
                tabs = dict(zip(
                    ["dashboard","facturacion","historial"],
                    st.tabs(["🏠 Dashboard","💵 Facturación","📊 Historial"])
                ))

        # ─── RENDERIZADO DE MÓDULOS ───
        if "dashboard" in tabs:
            with tabs["dashboard"]: dashboard.mostrar(mi_taller)
                
        if "recibir" in tabs:
            with tabs["recibir"]: recibos.mostrar(mi_taller, lista_productos_mp, tipo_negocio)

        if "ordenes" in tabs:
            with tabs["ordenes"]: ordenes.render(mi_taller, lista_productos_mp, lista_clientes)
                
        if "ensamble" in tabs:
            with tabs["ensamble"]: ensamble.mostrar(mi_taller, lista_clientes)

        if "entregar" in tabs:
            with tabs["entregar"]: entregar.mostrar(mi_taller, lista_clientes)

        if "trabajos" in tabs:
            with tabs["trabajos"]: trabajos.mostrar(mi_taller)

        if "inventario" in tabs:
            with tabs["inventario"]: inventario.mostrar(mi_taller, tipo_negocio)

        if "trazos" in tabs:
            with tabs["trazos"]: trazo.mostrar(mi_taller, tipo_negocio)

        if "facturacion" in tabs:
            with tabs["facturacion"]: facturacion.mostrar(mi_taller)

        if "historial" in tabs:
            with tabs["historial"]: historial.mostrar(mi_taller)

        if "empleados" in tabs:
            with tabs["empleados"]: admin.mostrar_empleados(mi_taller)

        if "catalogos" in tabs:
            with tabs["catalogos"]: admin.mostrar_catalogos(mi_taller, tipo_negocio)

        if "correcciones" in tabs:
            with tabs["correcciones"]: admin.mostrar_correcciones(mi_taller)

        if "config" in tabs:
            with tabs["config"]: config.mostrar(mi_taller)
