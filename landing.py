import streamlit as st

st.set_page_config(page_title="Taller SaaS", page_icon="🏭", layout="wide")

# --- CSS BÁSICO ---
st.markdown("""
<style>
    #MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}
    .stApp { background-color: #F8FAFC; }
    .stButton > button { background-color: #2563EB; color: white; border-radius: 8px; height: 50px; font-size: 18px; font-weight: bold; border: none; }
    .price-card { background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); text-align: center; height: 100%; border: 1px solid #E2E8F0; }
    .price-card h3 { margin-bottom: 10px; color: #0F172A; }
    .price-card .price { font-size: 40px; font-weight: bold; color: #2563EB; margin: 20px 0; }
    .price-card ul { list-style: none; padding: 0; text-align: left; color: #475569; }
    .price-card ul li { margin-bottom: 10px; font-size: 15px; }
</style>
""", unsafe_allow_html=True)

# --- HEADER ---
st.markdown("<div style='text-align: center; margin-bottom: 40px; margin-top: 20px;'><h1 style='font-size: 60px; font-weight: 800; color: #0F172A; line-height: 1.1; letter-spacing: -1px;'>Conectamos cada proceso.<br><span style='color: #2563EB;'>Potenciamos tu empresa.</span></h1><p style='font-size: 20px; color: #64748B; max-width: 700px; margin: 20px auto;'>Centraliza la operación de tu taller de submaquila. Controla tu inventario, ensambla productos y cobra a tiempo, todo desde una sola plataforma.</p><a href='http://localhost:8501' target='_blank'><button style='background-color: #0F172A; color: white; border: none; padding: 16px 40px; border-radius: 8px; font-size: 18px; font-weight: bold; cursor: pointer; margin-top: 10px;'>Solicita tu demo →</button></a><p style='font-size: 12px; color: #94A3B8; margin-top: 15px;'>+100 talleres ya operan con Taller SaaS</p></div>", unsafe_allow_html=True)

# --- MOCKUP ---
col_espacio, col_mockup, col_espacio2 = st.columns([1, 2, 1])
with col_mockup:
    st.markdown("<div style='position: relative; background: #F1F5F9; padding: 20px; border-radius: 20px; border: 1px solid #E2E8F0; height: 400px; overflow: hidden;'><div style='position: absolute; top: 20px; left: 20px; background: white; padding: 15px; border-radius: 12px; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1); width: 160px; z-index: 2;'><p style='margin:0; font-size: 12px; color: #64748B;'>Finanzas</p><h3 style='margin:5px 0; font-size: 24px; color: #0F172A;'>$1.8M</h3><p style='margin:0; font-size: 12px; color: #10B981;'>↑ 9.6% <span style='color:#94A3B8;'>vs. período anterior</span></p></div><div style='position: absolute; top: 40px; right: 20px; background: white; padding: 15px; border-radius: 12px; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1); width: 160px; z-index: 2;'><p style='margin:0; font-size: 12px; color: #64748B;'>Operaciones</p><h3 style='margin:5px 0; font-size: 24px; color: #0F172A;'>568</h3><p style='margin:0; font-size: 12px; color: #10B981;'>↑ 6.3% <span style='color:#94A3B8;'>vs. período anterior</span></p></div><div style='position: absolute; bottom: 40px; left: 30px; background: white; padding: 15px; border-radius: 12px; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1); width: 160px; z-index: 2;'><p style='margin:0; font-size: 12px; color: #64748B;'>Inventario</p><h3 style='margin:5px 0; font-size: 24px; color: #0F172A;'>15</h3><p style='margin:0; font-size: 12px; color: #10B981;'>↑ 11.3% <span style='color:#94A3B8;'>vs. período anterior</span></p></div><div style='position: absolute; bottom: 20px; right: 40px; background: white; padding: 15px; border-radius: 12px; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1); width: 160px; z-index: 2;'><p style='margin:0; font-size: 12px; color: #64748B;'>Clientes Activos</p><h3 style='margin:5px 0; font-size: 24px; color: #0F172A;'>1,248</h3><p style='margin:0; font-size: 12px; color: #10B981;'>↑ 8.2% <span style='color:#94A3B8;'>vs. período anterior</span></p></div><div style='position: absolute; top: 100px; left: 50%; transform: translateX(-50%); background: #FFFFFF; width: 75%; height: 280px; border-radius: 12px; box-shadow: 0 25px 50px -12px rgba(0,0,0,0.25); border: 1px solid #E2E8F0; overflow: hidden; display: flex;'><div style='width: 20%; background: #F8FAFC; border-right: 1px solid #E2E8F0; padding: 10px;'><div style='height: 8px; width: 80%; background: #CBD5E1; border-radius: 4px; margin-bottom: 15px;'></div><div style='height: 8px; width: 60%; background: #E2E8F0; border-radius: 4px; margin-bottom: 8px;'></div><div style='height: 8px; width: 70%; background: #E2E8F0; border-radius: 4px; margin-bottom: 8px;'></div><div style='height: 8px; width: 50%; background: #E2E8F0; border-radius: 4px;'></div></div><div style='width: 80%; padding: 15px;'><div style='height: 10px; width: 40%; background: #CBD5E1; border-radius: 4px; margin-bottom: 20px;'></div><div style='display: flex; gap: 10px; margin-bottom: 20px;'><div style='flex: 1; height: 50px; background: #F1F5F9; border-radius: 6px;'></div><div style='flex: 1; height: 50px; background: #F1F5F9; border-radius: 6px;'></div><div style='flex: 1; height: 50px; background: #F1F5F9; border-radius: 6px;'></div></div><div style='width: 100%; height: 100px; background: #F8FAFC; border-radius: 6px; border: 1px solid #E2E8F0; padding: 10px;'><div style='height: 6px; width: 90%; background: #E2E8F0; margin-bottom: 8px;'></div><div style='height: 6px; width: 80%; background: #E2E8F0; margin-bottom: 8px;'></div><div style='height: 6px; width: 85%; background: #E2E8F0; margin-bottom: 8px;'></div><div style='height: 6px; width: 60%; background: #E2E8F0;'></div></div></div></div></div>", unsafe_allow_html=True)

st.divider()

# --- LOGOS ---
st.markdown("<p style='text-align: center; color: #94A3B8; font-size: 14px; letter-spacing: 2px; margin-top: 40px; margin-bottom: 20px;'>EMPRESAS QUE OPERAN CON TALLER SAAS</p>", unsafe_allow_html=True)
col_log1, col_log2, col_log3, col_log4 = st.columns(4)
with col_log1: st.markdown("<h3 style='text-align: center; color: #CBD5E1;'>HALDEX</h3>", unsafe_allow_html=True)
with col_log2: st.markdown("<h3 style='text-align: center; color: #CBD5E1;'>ACEROS NORTE</h3>", unsafe_allow_html=True)
with col_log3: st.markdown("<h3 style='text-align: center; color: #CBD5E1;'>MAQ. INDUSTRIAL</h3>", unsafe_allow_html=True)
with col_log4: st.markdown("<h3 style='text-align: center; color: #CBD5E1;'>TECNO-TALLER</h3>", unsafe_allow_html=True)

st.markdown("<br><br>", unsafe_allow_html=True)

# --- PROBLEMA / SOLUCIÓN ---
st.markdown("<h2 style='text-align: center; color: #0F172A; margin-top: 50px;'>¿Por qué dejar de usar Excel?</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #64748B; margin-bottom: 40px;'>Los talleres pierden tiempo y dinero por no tener control de sus lotes y entregas.</p>", unsafe_allow_html=True)

col_p1, col_p2, col_p3 = st.columns(3)
with col_p1: st.markdown("<div style='background: white; padding: 30px; border-radius: 12px; text-align: center; border: 1px solid #E2E8F0; height: 100%;'><h1 style='font-size: 40px; margin: 0;'>❌</h1><h3>Sin control de lotes</h3><p style='color: #64748B;'>No sabes qué pieza se fue a qué cliente ni en qué fecha.</p></div>", unsafe_allow_html=True)
with col_p2: st.markdown("<div style='background: white; padding: 30px; border-radius: 12px; text-align: center; border: 1px solid #E2E8F0; height: 100%;'><h1 style='font-size: 40px; margin: 0;'>❌</h1><h3>Errores en entregas</h3><p style='color: #64748B;'>Pierdes piezas o entregas de más porque no hay un sistema que valide.</p></div>", unsafe_allow_html=True)
with col_p3: st.markdown("<div style='background: white; padding: 30px; border-radius: 12px; text-align: center; border: 1px solid #E2E8F0; height: 100%;'><h1 style='font-size: 40px; margin: 0;'>❌</h1><h3>Facturas a 40 días</h3><p style='color: #64748B;'>Se te pasa la fecha de cobro y te quedas sin flujo de efectivo.</p></div>", unsafe_allow_html=True)

st.markdown("<br><br>", unsafe_allow_html=True)

# --- CARACTERÍSTICAS ---
st.markdown("<h2 style='text-align: center; color: #0F172A;'>La solución que tu negocio necesita</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #64748B; margin-bottom: 40px;'>Todo lo que un taller de submaquila requiere, en un solo software.</p>", unsafe_allow_html=True)

col_f1, col_f2, col_f3, col_f4 = st.columns(4)
features = [("📦", "Inventario de Materia Prima", "Recibe lotes, genera etiquetas con código de barras y controla tus existencias."), ("🛠️", "Ensamble de Producto", "Convierte materia prima en producto terminado con un clic y descuenta del inventario."), ("📤", "Entregas y Etiquetas", "Escanea y entrega producto terminado a tus clientes sin errores de conteo."), ("💵", "Facturación y Cobranza", "Genera facturas automáticas, calcula 40 días de crédito y marca como pagadas.")]
for i, (icon, title, desc) in enumerate(features):
    with [col_f1, col_f2, col_f3, col_f4][i]:
        st.markdown(f"<div style='background: white; padding: 20px; border-radius: 12px; border: 1px solid #E2E8F0; height: 100%;'><h2 style='margin-top: 0;'>{icon}</h2><h4>{title}</h4><p style='color: #64748B; font-size: 14px;'>{desc}</p></div>", unsafe_allow_html=True)

st.markdown("<br><br>", unsafe_allow_html=True)

# --- PRECIOS ---
st.markdown("<h2 style='text-align: center; color: #0F172A;'>Planes y Precios</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #64748B; margin-bottom: 40px;'>Elige el plan que se adapte al tamaño de tu taller.</p>", unsafe_allow_html=True)

col_precio1, col_precio2, col_precio3 = st.columns(3)
with col_precio1: st.markdown("<div class='price-card'><h3>Básico</h3><div class='price'>$399 <span style='font-size:16px; color:#64748B;'>/mes</span></div><ul><li>✅ 1 usuario (Dueño)</li><li>✅ Inventario y Ensamble</li><li>✅ 500 etiquetas al mes</li><li>✅ Soporte por correo</li></ul><br><a href='http://localhost:8501' style='display:block; background:#2563EB; color:white; padding:12px; border-radius:8px; text-decoration:none; font-weight:bold;'>Comenzar</a></div>", unsafe_allow_html=True)
with col_precio2: st.markdown("<div class='price-card' style='border: 2px solid #2563EB; transform: scale(1.05);'><div style='background: #2563EB; color: white; padding: 5px; border-radius: 20px; font-size: 12px; margin-bottom: 10px; font-weight: bold;'>RECOMENDADO</div><h3>Pro</h3><div class='price'>$799 <span style='font-size:16px; color:#64748B;'>/mes</span></div><ul><li>✅ 5 usuarios (Dueño + Almacén)</li><li>✅ Todo lo del plan Básico</li><li>✅ 5,000 etiquetas al mes</li><li>✅ Dashboard con gráficas</li></ul><br><a href='http://localhost:8501' style='display:block; background:#2563EB; color:white; padding:12px; border-radius:8px; text-decoration:none; font-weight:bold;'>Comenzar</a></div>", unsafe_allow_html=True)
with col_precio3: st.markdown("<div class='price-card'><h3>Business</h3><div class='price'>$1,499 <span style='font-size:16px; color:#64748B;'>/mes</span></div><ul><li>✅ Usuarios ilimitados</li><li>✅ Todo lo del plan Pro</li><li>✅ Facturación CFDI</li><li>✅ Soporte prioritario</li></ul><br><a href='http://localhost:8501' style='display:block; background:#2563EB; color:white; padding:12px; border-radius:8px; text-decoration:none; font-weight:bold;'>Comenzar</a></div>", unsafe_allow_html=True)

# --- FOOTER ---
st.markdown("<div style='text-align: center; color: #64748B; padding: 40px 0; border-top: 1px solid #E2E8F0; margin-top: 50px;'><p><strong>Taller SaaS</strong> © 2026. Hecho en México para talleres de submaquila.</p><p style='font-size: 12px;'>Términos y Condiciones · Aviso de Privacidad · Contacto: hola@tallersaas.com</p></div>", unsafe_allow_html=True)