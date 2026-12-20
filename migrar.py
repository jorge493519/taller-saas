import psycopg2

# La URL de conexión a Supabase con tu contraseña
DATABASE_URL = DATABASE_URL = "postgresql://postgres.werfcoacqzyxdrjzwhng:PMn97VA6thuqj1Vp@aws-0-us-east-2.pooler.supabase.com:5432/postgres"


def crear_tablas():
    try:
        print("Conectando a Supabase...")
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        
        # 1. Tabla usuarios
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE, name TEXT, email TEXT,
                password TEXT, tenant_id TEXT, role TEXT,
                estado TEXT DEFAULT 'Activo'
            );
        """)
        
        # 2. Tabla recepciones
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS recepciones (
                id SERIAL PRIMARY KEY, 
                tenant_id TEXT, producto TEXT, lote TEXT, 
                batch_proveedor TEXT, cantidad INTEGER, fecha TEXT
            );
        """)
        
        # 3. Tabla facturas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS facturas (
                id SERIAL PRIMARY KEY, 
                tenant_id TEXT, cliente TEXT, monto REAL, 
                fecha_emision TEXT, fecha_pago TEXT, 
                fecha_pago_real TEXT, estado TEXT, folio_real TEXT
            );
        """)
        
        # 4. Catálogo de clientes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS catalogo_clientes (
                id SERIAL PRIMARY KEY,
                tenant_id TEXT, nombre TEXT
            );
        """)
        
        # 5. Catálogo de productos
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS catalogo_productos (
                id SERIAL PRIMARY KEY,
                tenant_id TEXT, nombre TEXT, tipo TEXT
            );
        """)
        
        conn.commit()
        print("✅ ¡Tablas creadas exitosamente en Supabase!")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Error al conectar: {e}")

if __name__ == "__main__":
    crear_tablas()
