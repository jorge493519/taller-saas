# ordenes.py
import streamlit as st
from datetime import datetime, timedelta
from utils import get_db, generar_pdf_orden_trabajo

def crear_orden(taller, producto, lote, batch, cantidad, tipo_operacion, requiere_ensamble,
                operario, maquina, horas_estimadas, ubicacion_material, ubicacion_consumibles):
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM ordenes_trabajo WHERE tenant_id = %s", (taller,))
        siguiente = cur.fetchone()[0]
        numero = f"OT-{datetime.now().year}-{siguiente:05d}"
        cur.execute("""
            INSERT INTO ordenes_trabajo
            (tenant_id, numero_orden, producto, lote, batch_proveedor, cantidad,
             tipo_operacion, requiere_ensamble, operario_asignado, maquina_asignada,
             horas_estimadas, ubicacion_material, ubicacion_consumibles, estatus)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'Pendiente')
            RETURNING id
        """, (taller, numero, producto, lote, batch, cantidad, tipo_operacion,
              requiere_ensamble, operario, maquina, horas_estimadas,
              ubicacion_material, ubicacion_consumibles))
        orden_id = cur.fetchone()[0]
        conn.commit()
    return orden_id, numero

def iniciar_orden(orden_id):
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("""
            UPDATE ordenes_trabajo
            SET hora_inicio_real = NOW(),
                hora_fin_estimada = NOW() + (horas_estimadas || ' hours')::interval,
                estatus = 'En proceso'
            WHERE id = %s
            RETURNING numero_orden
        """, (orden_id,))
        row = cur.fetchone()
        conn.commit()
    return row

def terminar_orden(orden_id):
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("UPDATE ordenes_trabajo SET estatus = 'Terminado' WHERE id = %s", (orden_id,))
        conn.commit()

def listar_ordenes(taller, estatus=None):
    conn = get_db()
    with conn.cursor() as cur:
        if estatus:
            cur.execute("""
                SELECT id, numero_orden, producto, lote, batch_proveedor, cantidad,
                       tipo_operacion, requiere_ensamble, operario_asignado, maquina_asignada,
                       hora_inicio_real, horas_estimadas, hora_fin_estimada, estatus,
                       ubicacion_material, ubicacion_consumibles, creado_en
                FROM ordenes_trabajo
                WHERE tenant_id = %s AND estatus = %s
                ORDER BY creado_en DESC
            """, (taller, estatus))
        else:
            cur.execute("""
                SELECT id, numero_orden, producto, lote, batch_proveedor, cantidad,
                       tipo_operacion, requiere_ensamble, operario_asignado, maquina_asignada,
                       hora_inicio_real, horas_estimadas, hora_fin_estimada, estatus,
                       ubicacion_material, ubicacion_consumibles, creado_en
                FROM ordenes_trabajo
                WHERE tenant_id = %s
                ORDER BY creado_en DESC
            """, (taller,))
        return cur.fetchall()

def render(taller, lista_productos_mp, lista_clientes):
    st.subheader("🧾 Órdenes de Trabajo")

    tab_crear, tab_piso, tab_historial = st.tabs(["➕ Crear orden", "🏭 Piso de producción", "📜 Historial"])

    with tab_crear:
        with st.form("form_ot", clear_on_submit=True):
            producto = st.selectbox("Producto", lista_productos_mp)
            lote = st.text_input("Lote interno")
            batch = st.text_input("Batch proveedor")
            cantidad = st.number_input("Cantidad", min_value=1, value=1)
            tipo_operacion = st.selectbox("Tipo de operación", ["Ensamble", "Soldadura", "Maquinado", "Acabado", "Mixto"])
            requiere_ensamble = st.checkbox("¿Requiere ensamble?", value=(tipo_operacion in ["Ensamble", "Mixto"]))
            operario = st.text_input("Operario asignado")
            maquina = st.text_input("Máquina asignada (ej. Máquina 6)")
            horas = st.number_input("Horas estimadas", min_value=0.5, value=1.0, step=0.5)
            ubicacion_material = st.text_input("Ubicación del material (ej. F-1 C-3)")
            ubicacion_consumibles = st.text_input("Ubicación de consumibles (ej. F-2 C-5)")
            crear = st.form_submit_button("🧾 Crear orden de trabajo", type="primary")

            if crear and producto:
                orden_id, numero = crear_orden(
                    taller, producto, lote, batch, cantidad, tipo_operacion, requiere_ensamble,
                    operario, maquina, horas, ubicacion_material, ubicacion_consumibles
                )
                st.success(f"✅ Orden {numero} creada (ID {orden_id}).")
                st.info(f"📌 Ubicación material: {ubicacion_material or 'No asignada'} | Consumibles: {ubicacion_consumibles or 'No asignada'}")

    with tab_piso:
        st.markdown("### 🏭 Piso de producción en tiempo real")
        ordenes = listar_ordenes(taller)
        if not ordenes:
            st.info("No hay órdenes registradas.")
        else:
            for o in ordenes:
                (oid, numero, prod, lote, batch, cant, tipo_op, req_ens, operario, maquina,
                 inicio, horas_est, fin_est, estatus, ubi_mat, ubi_cons, creado) = o

                if estatus == "Terminado":
                    semaforo = "⚪ Terminado"
                elif inicio is None:
                    semaforo = "🟢 Pendiente"
                else:
                    ahora = datetime.now(inicio.tzinfo)
                    if ahora > fin_est:
                        semaforo = f"🔴 Retrasado ({ahora - fin_est})"
                    elif (fin_est - ahora) < timedelta(hours=1):
                        semaforo = "🟡 Por vencer"
                    else:
                        semaforo = "🟢 En tiempo"

                st.markdown(f"**{numero}** - {prod} ({cant} pzas) | {operario or 'Sin operario'} | {maquina or 'Sin máquina'} | {semaforo}")

                col1, col2, col3 = st.columns(3)
                with col1:
                    if estatus == "Pendiente":
                        if st.button(f"▶️ Iniciar {numero}", key=f"ini_{oid}"):
                            iniciar_orden(oid)
                            st.success(f"Orden {numero} iniciada.")
                            st.rerun()
                with col2:
                    if estatus == "En proceso":
                        if st.button(f"✅ Terminar {numero}", key=f"fin_{oid}"):
                            terminar_orden(oid)
                            st.success(f"Orden {numero} terminada.")
                            st.rerun()
                with col3:
                    if st.button(f"🖨️ Hoja PDF", key=f"pdf_{oid}"):
                        orden_data = {
                            "numero_orden": numero,
                            "producto": prod,
                            "cantidad": cant,
                            "tipo_operacion": tipo_op,
                            "requiere_ensamble": req_ens,
                            "operario": operario,
                            "maquina": maquina,
                            "horas_estimadas": horas_est,
                            "hora_inicio": inicio,
                            "hora_fin_estimada": fin_est,
                            "ubicacion_material": ubi_mat,
                            "ubicacion_consumibles": ubi_cons,
                            "fecha_creacion": str(creado),
                        }
                        pdf = generar_pdf_orden_trabajo(orden_data, taller)
                        st.download_button(
                            "📄 Descargar PDF",
                            pdf,
                            f"OT_{numero}.pdf",
                            "application/pdf",
                            key=f"dl_{oid}"
                        )

    with tab_historial:
        st.markdown("### 📜 Historial de órdenes")
        ordenes = listar_ordenes(taller)
        if ordenes:
            st.dataframe(
                [{
                    "Orden": o[1], "Producto": o[2], "Cantidad": o[5],
                    "Tipo": o[6], "Operario": o[8], "Máquina": o[9],
                    "Inicio": o[10], "Fin estimado": o[12], "Estatus": o[13]
                } for o in ordenes],
                use_container_width=True
            )
        else:
            st.info("Sin órdenes en el historial.")