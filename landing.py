import streamlit as st

st.set_page_config(page_title="Taller SaaS - Gestión Industrial", layout="wide")

# ─── ESTILOS CSS (AZUL CNC Y BLANCO) ───
st.markdown("""
<style>
    /* Fondo principal blanco */
    .stApp { background-color: #F8F9FA; color: #1E293B; }
    
    /* Títulos en azul oscuro industrial */
    h1, h2, h3 { color: #0F172A !important; font-family: 'Segoe UI', sans-serif; }
    
    /* Botón principal: Azul eléctrico */
    .stButton>button {
        background-color: #0056B3; /* Azul CNC */
        color: white;
        border-radius: 4px; 
        height: 3em;
        width: 100%;
        font-size: 16px;
        font-weight: bold;
        border: none;
        transition: background-color 0.3s;
    }
    .stButton>button:hover { background-color: #004085; }
    
    /* Tarjetas de características */
    .feature-card {
        background-color: white;
        padding: 25px;
        border-radius: 8px;
        border-top: 4px solid #0056B3;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        margin-bottom: 20px;
        height: 100%;
    }
    .feature-card h3 { color: #1E293B !important; font-size: 18px; }
    .feature-card p { color: #475569; }
    
    /* Tarjetas de precios */
    .price-card {
        background-color: white;
        padding: 30px;
        border-radius: 8px;
        text-align: center;
        border: 1px solid #E2E8F0;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    }
    .price-card h2 { color: #0056B3 !important; }
    .price-card h1 { color: #1E293B !important; font-size: 40px; }
    .price-card p { color: #475569; }
    .price-card hr { border-color: #E2E8F0; }
    
    /* Destacar plan intermedio */
    .popular {
        border: 2px solid #0056B3;
        transform: scale(1.02); 
        box-shadow: 0 8px 15px rgba(0,86,179,0.15);
    }
    
    /* Barra superior de navegación simulada */
    .navbar {
        background-color: #0056B3;
        padding: 15px 30px;
        border-radius: 8px;
        margin-bottom: 30px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        color: white;
    }
    
    /* Simulador de pantallas (Mockups) */
    .mockup-box {
        background-color: #E2E8F0;
        height: 250px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        border: 2px solid #CBD5E1;
        margin-bottom: 10px;
    }
    
    /* Caja destacada de IA */
    .ia-box {
        background: linear-gradient(135deg, #0056B3 0%, #003d82 100%);
        color: white;
        padding: 40px;
        border-radius: 12px;
        text-align: center;
        margin: 40px 0;
    }
    .ia-box h2 { color: white !important; }
    .ia-box p { font-size: 18px; color: #E2E8F0; }
</style>
""", unsafe_allow_html=True)

# ─── BARRA DE NAVEGACIÓN ───
st.markdown("""
<div class="navbar">
    <h2 style="color: white !important; margin: 0;">⚙️ TallerSaaS CNC</h2>
    <div>
        <span style="margin-right: 20px; font-weight: bold;">Características</span>
        <span style="margin-right: 20px; font-weight: bold;">Precios</span>
        <span style="font-weight: bold;">Iniciar Sesión</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ─── HERO SECTION ───
col_hero_text, col_hero_img = st.columns([1.2, 1])

with col_hero_text:
    st.title("Control total de tu taller en la palma de tu mano.")
    st.subheader("Software de gestión para talleres de CNC, Soldadura y Mecánica de precisión.")
    st.write("Optimiza tus tiempos, reduce el desperdicio de material y entrega a tiempo. Todo desde la nube, sin instalar nada.")
    st.write("") 
    st.button("🚀 Prueba Gratis 14 días", key="cta_hero")
    
with col_hero_img:
    # Aquí puedes poner un st.image() cuando tengas la foto real
    st.markdown("""
    <div style="background-color: #E2E8F0; height: 300px; border-radius: 8px; display: flex; align-items: center; justify-content: center; border: 2px dashed #94A3B8;">
        <h3 style="color: #64748B !important; margin: 0;">🖼️ Imagen de Fresadora CNC</h3>
    </div>
    """, unsafe_allow_html=True)

st.write("---")

# ─── LOS 3 DOLORES ───
st.header("¿Problemas en el piso de producción?")
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="feature-card">
        <h3>📉 Desperdicio de Material</h3>
        <p>No saber cuánta materia prima se gastó en un trabajo te cuesta dinero.</p>
        <p><strong>✅ Solución:</strong> Descuento exacto de insumos por Orden de Trabajo.</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <h3>⏱️ Tiempos Muertos</h3>
        <p>No saber en qué etapa va cada pieza o proyecto genera retrasos.</p>
        <p><strong>✅ Solución:</strong> Tablero Kanban visual en tiempo real.</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="feature-card">
        <h3>💸 Cuentas por Cobrar</h3>
        <p>Entregas mercancía y luego se te olvida a quién facturarle.</p>
        <p><strong>✅ Solución:</strong> Control de Remisiones y Cobranza automatizada.</p>
    </div>
    """, unsafe_allow_html=True)

st.write("---")

# ─── GALERÍA DE PANTALLAS (MOCKUPS) ───
st.header("Así se ve tu taller con nosotros")
st.write("Interfaz intuitiva, diseñada para que tus operadores la usen sin necesidad de capacitación.")
st.write("")

col_m1, col_m2, col_m3 = st.columns(3)

with col_m1:
    st.markdown('<div class="mockup-box"><h3 style="color:#64748B !important;">📊 Dashboard</h3></div>', unsafe_allow_html=True)
    st.caption("Visualiza tus ingresos y KPIs en tiempo real.")

with col_m2:
    st.markdown('<div class="mockup-box"><h3 style="color:#64748B !important;">📋 Órdenes de Trabajo</h3></div>', unsafe_allow_html=True)
    st.caption("Arrastra y suelta tus proyectos en el tablero Kanban.")

with col_m3:
    st.markdown('<div class="mockup-box"><h3 style="color:#64748B !important;">📦 Inventario</h3></div>', unsafe_allow_html=True)
    st.caption("Control exacto de materia prima y productos terminados.")

st.write("---")

# ─── SECCIÓN DE IA ───
st.markdown("""
<div class="ia-box">
    <h2>🤖 Conoce a tu Nuevo Asistente con Inteligencia Artificial</h2>
    <p>No solo es un software, es un trabajador más. Nuestra IA te ayuda a:</p>
    <ul style="text-align: left; display: inline-block; margin-top: 20px; font-size: 16px;">
        <li>💬 <strong>Cotizar más rápido:</strong> "Calcula el costo de 50 piezas de acero de 1 pulgada".</li>
        <li>🎙️ <strong>Consultar por voz:</strong> "¿Cuánto inventario me queda de electrodo 6013?".</li>
        <li>📈 <strong>Analizar tu negocio:</strong> "¿Cuál fue mi producto más rentable el mes pasado?".</li>
    </ul>
</div>
""", unsafe_allow_html=True)

st.write("---")

# ─── PLANES ───
st.header("Planes diseñados para crecer contigo")
col_basico, col_inter, col_business = st.columns(3)

with col_basico:
    st.markdown("""
    <div class="price-card">
        <h2>Básico</h2>
        <h1>$300<span style="font-size:16px; color:#64748B;">/mes</span></h1>
        <p>Para talleres que inician su digitalización.</p>
        <hr>
        <p style="text-align: left;">✔️ 1 Usuario</p>
        <p style="text-align: left;">✔️ Recepción de Material</p>
        <p style="text-align: left;">✔️ Inventario Básico</p>
        <p style="text-align: left;">✔️ Órdenes de Trabajo simples</p>
    </div>
    """, unsafe_allow_html=True)
    st.button("Elegir Básico", key="btn_basico")

with col_inter:
    st.markdown("""
    <div class="price-card popular">
        <h2>Intermedio 🚀</h2>
        <h1>$600<span style="font-size:16px; color:#64748B;">/mes</span></h1>
        <p>El más elegido por talleres en crecimiento.</p>
        <hr>
        <p style="text-align: left;">✔️ Hasta 3 Usuarios</p>
        <p style="text-align: left;">✔️ Todo lo del Básico</p>
        <p style="text-align: left;">✔️ <strong>Consumo de material por OT</strong></p>
        <p style="text-align: left;">✔️ Cobranza y Remisiones</p>
    </div>
    """, unsafe_allow_html=True)
    st.button("Elegir Intermedio", key="btn_inter")

with col_business:
    st.markdown("""
    <div class="price-card">
        <h2>Business</h2>
        <h1>$1000<span style="font-size:16px; color:#64748B;">/mes</span></h1>
        <p>Control absoluto de tu operación industrial.</p>
        <hr>
        <p style="text-align: left;">✔️ Usuarios Ilimitados</p>
        <p style="text-align: left;">✔️ Todo lo del Intermedio</p>
        <p style="text-align: left;">✔️ <strong>Asistente de IA Integrado</strong></p>
        <p style="text-align: left;">✔️ Dashboard de Utilidad</p>
    </div>
    """, unsafe_allow_html=True)
    st.button("Elegir Business", key="btn_business")

st.write("---")
st.markdown("<p style='text-align: center; color: #64748B;'>© 2026 Taller SaaS. Todos los derechos reservados.</p>", unsafe_allow_html=True)