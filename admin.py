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
    
    st.info(f"📊 Plan actual: **{plan_actual.upper()}** | Usuarios: **{usuarios_actuales}/{limite}**")
    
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

    with st.form("form_empleado", clear_on_submit=True):
        col_emp1, col_emp2 = st.columns(2)
        with col_emp1:
            emp_user = st.text_input("Nombre de usuario del empleado")
            emp_name = st.text_input("Nombre completo")
            emp_email = st.text_input("Correo")
        with col_emp2:
            emp_pass = st.text_input("Contraseña temporal", type="password")
            emp_role = st.selectbox("Rol del empleado", ["almacen", "calidad", "contador", "disenador"])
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
