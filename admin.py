# admin.py
import streamlit as st
from datetime import datetime
import streamlit_authenticator as stauth
from utils import get_db

# ─── LÍMITES POR PLAN ───
LIMITES_PLAN = {
    "basico": 10,
    "intermedio": 50,
    "alto": 999999,
}

UNIDADES = ["pza", "m", "m2"]

# ─── ROLES POR TIPO DE NEGOCIO ───
ROLES_POR_NEGOCIO = {
    "taller":    ["almacen", "calidad", "contador", "operador"],
    "herreria":  ["almacen", "soldador", "disenador", "contador"],
    "paileria":  ["almacen", "trazador", "roladero", "operador_plasma", "soldador", "contador"],
    "imprenta":  ["almacen", "disenador", "operador", "contador"],
    "mecanico":  ["almacen", "mecanico", "contador"],
    "otro":      ["almacen", "operador", "contador"],
}

def mostrar_empleados(mi_taller):
    st.subheader("👥 Gestión de Empleados")
    conn = get_db()
    
    cursor = conn.cursor()
    cursor.execute("SELECT plan FROM usuarios WHERE tenant_id = %s AND role = 'admin' LIMIT 1", (mi_taller,))
    row_plan = cursor.fetchone()
    plan_actual = row_plan[0] if row_plan and row_plan[0] else "basico"
    limite = LIMITES_PLAN.get(plan_actual, 10)
    
    cursor.execute("SELECT tipo_negocio FROM usuarios WHERE tenant_id = %s AND role = 'admin' LIMIT 1", (mi_taller,))
    row_tn = cursor.fetchone()
    tipo_negocio_taller = row_tn[0] if row_tn and row_tn[0] else "taller"
    
    cursor.execute("SELECT COUNT(*) FROM usuarios WHERE tenant_id = %s", (mi_taller,))
    usuarios_actuales = cursor.fetchone()[0]
    cursor.close()
    
    st.info(f"📊 Plan actual: **{plan_actual.upper()}** | Usuarios: **{usuarios_actuales}/{limite}** | Negocio: **{tipo_negocio_taller.upper()}**")
    
    def agregar_empleado(username, name, email, password, tenant_id, role, tipo_negocio):
        hashed_password = stauth.Hasher.hash(password)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO usuarios (username, name, email, password, tenant_id, role, estado, tipo_negocio) VALUES (%s, %s, %s, %s, %s, %s, 'Activo', %s)",
                (username, name, email, hashed_password, tenant_id, role, tipo_negocio)
            )
            conn.commit()
            cursor.close()
            return True, "Empleado agregado con éxito."
        except Exception as e:
            conn.rollback()
            return False, f"Error: El nombre de usuario ya está en uso."

    roles_disponibles = ROLES_POR_NEGOCIO.get(tipo_negocio_taller, ["almacen", "calidad", "contador"])

    with st.form("form_empleado", clear_on_submit=True):
        col_emp1, col_emp2 = st.columns(2)
        with col_emp1:
            emp_user = st.text_input("Nombre de usuario del empleado")
            emp_name = st.text_input("Nombre completo")
            emp_email = st.text_input("Correo")
        with col_emp2:
            emp_pass = st.text_input("Contraseña temporal", type="password")
            emp_role = st.selectbox("Rol del empleado", roles_disponibles)
        agregar = st.form_submit_button("➕ Agregar Empleado", type="primary")
        if agregar:
            if usuarios_actuales >= limite:
                st.error(f"❌ Límite del plan {plan_actual.upper()} alcanzado ({limite} usuarios incluyendo al dueño). Actualiza a un plan superior para agregar más empleados.")
            elif emp_user and emp_name and emp_pass:
                exito, mensaje = agregar_empleado(emp_user, emp_name, emp_email, emp_pass, mi_taller, emp_role, tipo_negocio_taller)
                if exito: 
                    st.success(f"✅ {mensaje}")
                    st.rerun()
                else: 
                    st.error(f"❌ {mensaje}")
            else: 
                st.warning("⚠️ Llena todos los campos obligatorios.")
    st.divider()
    st.markdown("### Empleados actuales de tu taller")
    cursor = conn.cursor()
    cursor.execute("SELECT username, name, role FROM usuarios WHERE tenant_id = %s AND role != 'admin'", (mi_taller,))
    empleados = cursor.fetchall()
    cursor.close()
    
    if empleados:
        for emp in empleados: st.text(f"👤 {emp[1]} ({emp[0]}) - Rol: {emp[2].upper()}")
    else: st.caption("Aún no has agregado empleados.")


def mostrar_catalogos(mi_taller, tipo_negocio="taller"):
    st.subheader("📋 Catálogos del Taller")
    conn = get_db()
    col_cli, col_prod = st.columns(2)
    
    with col_cli:
        st.markdown("### Clientes")
        with st.form("form_cliente", clear_on_submit=True):
            nuevo_cliente = st.text_input("Nombre del Cliente")
            guardar_cli = st.form_submit_button("➕ Agregar Cliente")
            if guardar_cli and nuevo_cliente:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO catalogo_clientes (tenant_id, nombre) VALUES (%s,%s)", (mi_taller, nuevo_cliente))
                conn.commit()
                cursor.close()
                st.success("✅ Cliente agregado."); st.rerun()
        
        st.markdown("**Clientes actuales:**")
        cursor = conn.cursor()
        cursor.execute("SELECT id, nombre FROM catalogo_clientes WHERE tenant_id = %s", (mi_taller,))
        clientes = cursor.fetchall()
        cursor.close()
        
        if clientes:
            for c in clientes:
                col_nombre, col_borrar = st.columns([3, 1])
                with col_nombre: st.text(f"🏢 {c[1]}")
                with col_borrar:
                    if st.button("🗑️", key=f"del_cli_{c[0]}"):
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM catalogo_clientes WHERE id = %s AND tenant_id = %s", (c[0], mi_taller))
                        conn.commit()
                        cursor.close()
                        st.success(f"✅ Cliente {c[1]} borrado."); st.rerun()

    with col_prod:
        if tipo_negocio == "taller":
            st.markdown("### Productos (Materia Prima)")
            with st.form("form_producto", clear_on_submit=True):
                num_parte = st.text_input("Número de Parte (Ej. 0960016)")
                descripcion = st.text_input("Descripción (Ej. HOUSING FOR BRAKE CHAMBER)")
                tipo_prod = st.selectbox("Tipo", ["MP", "PT"])
                guardar_prod = st.form_submit_button("➕ Agregar Producto")
                if guardar_prod and num_parte and descripcion:
                    nombre_completo = f"{num_parte} - {descripcion}"
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO catalogo_productos (tenant_id, nombre, tipo) VALUES (%s,%s,%s)", (mi_taller, nombre_completo, tipo_prod))
                    conn.commit()
                    cursor.close()
                    st.success("✅ Producto agregado."); st.rerun()
            
            st.markdown("**Productos actuales:**")
            cursor = conn.cursor()
            cursor.execute("SELECT id, nombre, tipo FROM catalogo_productos WHERE tenant_id = %s", (mi_taller,))
            productos = cursor.fetchall()
            cursor.close()
            
            if productos:
                for p in productos:
                    col_nombre, col_borrar = st.columns([3, 1])
                    with col_nombre: st.text(f"📦 {p[1]} ({p[2]})")
                    with col_borrar:
                        if st.button("🗑️", key=f"del_prod_{p[0]}"):
                            cursor = conn.cursor()
                            cursor.execute("DELETE FROM catalogo_productos WHERE id = %s AND tenant_id = %s", (p[0], mi_taller))
                            conn.commit()
                            cursor.close()
                            st.success(f"✅ Producto borrado."); st.rerun()
        else:
            # Modo Oficio: catálogo global filtrado por tipo_negocio + productos propios
            st.markdown("### Productos / Insumos")
            
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DISTINCT categoria FROM catalogo_productos 
                WHERE es_global = TRUE AND tipo_negocio = %s AND categoria IS NOT NULL
                ORDER BY categoria
            """, (tipo_negocio,))
            categorias_globales = [c[0] for c in cursor.fetchall()]
            cursor.close()
            
            if not categorias_globales:
                categorias_globales = ["Otros"]
            
            with st.form("form_producto_oficio", clear_on_submit=True):
                nombre_prod = st.text_input("Nombre del producto (Ej. Solera 1/4 x 2\")")
                tipo_prod = st.selectbox("Tipo", ["MP", "PT", "Insumo"])
                categoria_prod = st.selectbox("Categoría", categorias_globales)
                unidad_prod = st.selectbox("Unidad de medida", UNIDADES, format_func=lambda x: {"pza": "Pieza", "m": "Metro lineal (m)", "m2": "Metro cuadrado (m²)"}[x])
                guardar_prod = st.form_submit_button("➕ Agregar Producto propio")
                if guardar_prod and nombre_prod:
                    cursor = conn.cursor()
                    cursor.execute(
                        "INSERT INTO catalogo_productos (tenant_id, nombre, tipo, es_global, categoria, tipo_negocio, unidad) VALUES (%s, %s, %s, FALSE, %s, %s, %s)",
                        (mi_taller, nombre_prod, tipo_prod, categoria_prod, tipo_negocio, unidad_prod)
                    )
                    conn.commit()
                    cursor.close()
                    st.success("✅ Producto agregado."); st.rerun()
            
            st.markdown("**Productos globales (base):**")
            cursor = conn.cursor()
            cursor.execute("""
                SELECT nombre, categoria, unidad FROM catalogo_productos 
                WHERE es_global = TRUE AND tipo_negocio = %s 
                ORDER BY categoria, nombre
            """, (tipo_negocio,))
            globales = cursor.fetchall()
            cursor.close()
            
            if globales:
                categorias = {}
                for g in globales:
                    cat = g[1] or "Otros"
                    if cat not in categorias:
                        categorias[cat] = []
                    categorias[cat].append((g[0], g[2] or "pza"))
                
                for cat, prods in categorias.items():
                    st.markdown(f"🔹 **{cat}**")
                    for prod, uni in prods:
                        st.text(f"   • {prod} [{uni}]")
            else:
                st.caption("No hay productos globales para este tipo de negocio.")
            
            st.markdown("**Productos propios:**")
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, nombre, tipo, categoria, unidad FROM catalogo_productos WHERE tenant_id = %s AND (es_global = FALSE OR es_global IS NULL)",
                (mi_taller,)
            )
            propios = cursor.fetchall()
            cursor.close()
            
            if propios:
                for p in propios:
                    col_nombre, col_borrar = st.columns([3, 1])
                    with col_nombre: st.text(f"📦 {p[1]} ({p[2]}) - {p[3] or 'Sin categoría'} [{p[4] or 'pza'}]")
                    with col_borrar:
                        if st.button("🗑️", key=f"del_prod_{p[0]}"):
                            cursor = conn.cursor()
                            cursor.execute("DELETE FROM catalogo_productos WHERE id = %s AND tenant_id = %s", (p[0], mi_taller))
                            conn.commit()
                            cursor.close()
                            st.success(f"✅ Producto borrado."); st.rerun()
            else:
                st.caption("Aún no has agregado productos propios.")


def mostrar_correcciones(mi_taller):
    st.subheader("🛠️ Correcciones (Borrar movimientos equivocados)")
    st.caption("Si alguien se equivocó, selecciona el ID del movimiento y bórralo. El inventario se ajustará automáticamente.")
    conn = get_db()
    
    cursor = conn.cursor()
    cursor.execute("SELECT id, producto, lote, cantidad, fecha FROM recepciones WHERE tenant_id = %s ORDER BY id DESC LIMIT 15", (mi_taller,))
    filas = cursor.fetchall()
    cursor.close()
    
    if filas:
        for f in filas:
            tipo = "📥 Entrada" if f[3] > 0 else "📤 Salida"
            st.markdown(f"**ID {f[0]}**: {tipo} de {f[1]} (Lote: {f[2]}) - Cantidad: {f[3]} pzas - Fecha: {f[4][:10]}")
            confirmar = st.checkbox(f"Confirmar borrado del ID {f[0]}", key=f"check_{f[0]}")
            if confirmar:
                if st.button(f"🗑️ Borrar ID {f[0]} definitivamente", key=f"del_{f[0]}", type="primary"):
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM recepciones WHERE id = %s AND tenant_id = %s", (f[0], mi_taller))
                    conn.commit()
                    cursor.close()
                    st.success(f"✅ Movimiento ID {f[0]} borrado. El inventario se ajustó.")
                    st.rerun()
    else: st.info("No hay movimientos registrados.")

    st.divider()
    st.subheader("🧾 Correcciones de Facturación")
    st.caption("Borra facturas emitidas por error. Ojo: esto no devuelve el inventario, solo borra el registro de cobro.")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id, folio_real, cliente, monto, estado FROM facturas WHERE tenant_id = %s ORDER BY id DESC LIMIT 10", (mi_taller,))
    facturas_erroneas = cursor.fetchall()
    cursor.close()
    
    if facturas_erroneas:
        for f in facturas_erroneas:
            st.markdown(f"**Factura ID {f[0]}** - Folio: `{f[1] if f[1] else 'S/N'}` | Cliente: {f[2]} | Monto: **${f[3]:,.2f}** | Estado: {f[4]}")
            confirmar_factura = st.checkbox(f"Confirmar borrado de la factura ID {f[0]}", key=f"check_fact_{f[0]}")
            if confirmar_factura:
                if st.button(f"🗑️ Borrar Factura {f[0]} y ajustar inventario", key=f"del_fact_{f[0]}", type="primary"):
                    cursor = conn.cursor()
                    cursor.execute("SELECT id, cantidad FROM recepciones WHERE tenant_id = %s AND cantidad < 0 ORDER BY id DESC LIMIT 1", (mi_taller,))
                    mov_salida = cursor.fetchone()
                    
                    if mov_salida:
                        cursor.execute("DELETE FROM recepciones WHERE id = %s", (mov_salida[0],))
                        cursor.execute("DELETE FROM facturas WHERE id = %s AND tenant_id = %s", (f[0], mi_taller))
                        conn.commit()
                        st.success(f"✅ Factura {f[0]} borrada y {abs(mov_salida[1])} piezas devueltas al inventario.")
                    else:
                        cursor.execute("DELETE FROM facturas WHERE id = %s AND tenant_id = %s", (f[0], mi_taller))
                        conn.commit()
                        st.warning("⚠️ No se encontró el movimiento de salida. Borrando solo la factura.")
                    cursor.close()
                    st.rerun()
    else: st.info("No hay facturas registradas para borrar.")
