import base64
from io import BytesIO

def get_config_taller(mi_taller):
    """Devuelve dict con config del taller (o defaults)."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT nombre_comercial, direccion, telefono, email, logo_base64, folio_prefijo, folio_siguiente
        FROM config_taller WHERE tenant_id = %s
    """, (mi_taller,))
    row = cursor.fetchone()
    cursor.close()
    if not row:
        return {
            "nombre_comercial": "Mi Taller",
            "direccion": "",
            "telefono": "",
            "email": "",
            "logo_base64": None,
            "folio_prefijo": "OT",
            "folio_siguiente": 1,
        }
    return {
        "nombre_comercial": row[0] or "Mi Taller",
        "direccion": row[1] or "",
        "telefono": row[2] or "",
        "email": row[3] or "",
        "logo_base64": row[4],
        "folio_prefijo": row[5] or "OT",
        "folio_siguiente": row[6] or 1,
    }

def siguiente_folio(mi_taller):
    """Genera el siguiente folio y actualiza config_taller. Devuelve (folio, prefijo, siguiente)."""
    conn = get_db()
    cursor = conn.cursor()
    cfg = get_config_taller(mi_taller)
    prefijo = cfg["folio_prefijo"]
    siguiente = cfg["folio_siguiente"]
    folio = f"{prefijo}-{siguiente:04d}"
    cursor.execute("""
        INSERT INTO config_taller (tenant_id, folio_siguiente)
        VALUES (%s, %s)
        ON CONFLICT (tenant_id) DO UPDATE SET folio_siguiente = EXCLUDED.folio_siguiente
    """, (mi_taller, siguiente + 1))
    conn.commit()
    cursor.close()
    return folio, prefijo, siguiente + 1

def logo_bytes(mi_taller):
    """Devuelve bytes del logo (o None)."""
    cfg = get_config_taller(mi_taller)
    if cfg.get("logo_base64"):
        try:
            return base64.b64decode(cfg["logo_base64"])
        except Exception:
            return None
    return None
