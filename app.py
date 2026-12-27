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
