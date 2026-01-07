import streamlit as st
import math
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import base64
import os
import pandas as pd
import numpy as np
import datetime

# ============================
#   1. KONFIGURASI HALAMAN & CSS
# ============================
st.set_page_config(page_title="Kalkulator PLTS Pro", layout="wide")

def set_background(image_file):
    bg_img = 'none'
    if os.path.exists(image_file):
        with open(image_file, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        bg_img = f'url("data:image/png;base64,{data}")'

    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image: {bg_img}; background-size: cover; background-attachment: fixed; background-color: #f0f2f6; 
        }}
        
        /* SIDEBAR & INPUT BERSIH */
        section[data-testid="stSidebar"] > div {{ background-color: rgba(255, 255, 255, 0.95) !important; border-right: 1px solid #ddd; }}
        section[data-testid="stSidebar"] * {{ color: #000 !important; }}
        
        /* Input Field (Kotak Teks) */
        div[data-baseweb="input"], div[data-baseweb="select"] > div, .stNumberInput input {{
            background-color: #fff !important; color: #000 !important; border: 1px solid #ccc !important;
        }}
        
        /* === TAMBAHAN BARU: UBAH TOMBOL +/- JADI PUTIH === */
        div[data-testid="stNumberInput"] button {{
            background-color: #fff !important; /* Latar Putih */
            color: #000 !important;            /* Ikon Hitam */
            border: 1px solid #ccc !important; /* Garis Pinggir Abu */
        }}
        /* Efek saat mouse di atas tombol (Hover) */
        div[data-testid="stNumberInput"] button:hover {{
            background-color: #f0f0f0 !important;
            border-color: #bbb !important;
        }}
        /* ================================================= */

        button[kind="secondary"], button[kind="primary"] {{ background-color: #f8f9fa !important; color: #000 !important; border: 1px solid #ccc !important; }}
        
        /* KARTU */
        .card {{ background-color: #fff !important; color: #000 !important; padding: 20px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); margin-bottom: 20px; text-align: center; }}
        .card h2 {{ color: #0652DD !important; font-weight: 800; font-size: 2rem; margin: 5px 0; }}
        .title-container {{ background-color: #fff !important; padding: 20px; border-radius: 15px; text-align: center; margin-bottom: 30px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }}
        .main-title {{ color: #0652DD !important; font-weight: 900; font-size: 2.5rem; margin: 0; }}

        /* TABEL & INFO */
        table {{ width: 100%; background-color: #fff !important; color: #000 !important; }}
        th {{ background-color: #0652DD !important; color: white !important; padding: 12px; }}
        td {{ padding: 12px; border-bottom: 1px solid #ddd; color: #000 !important; }}
        .info-container {{ background-color: #fff !important; border-radius: 12px; padding: 20px; margin-top: 10px; border: 1px solid #ccc; }}
        .bat-border {{ border-left: 6px solid #0652DD; }} .scc-border {{ border-left: 6px solid #2ecc71; }}
        header {{ background: transparent !important; }}
        </style>
        """, unsafe_allow_html=True)

set_background("110473958_p0.jpg") # Ganti nama file jika perlu

# ============================
#   2. SIDEBAR: INPUT DATA UTAMA
# ============================
st.sidebar.markdown("### ⚙️ Konfigurasi Sistem")
tipe_sistem = st.sidebar.selectbox("Tipe Sistem", ["Off-Grid (Baterai Mandiri)", "DC Only (Tanpa Inverter)", "Hybrid", "On-Grid"])

st.sidebar.markdown("---")
st.sidebar.markdown("### ⚡ Kebutuhan Energi (Sizing)")
# Input ini digunakan untuk menghitung rekomendasi jumlah panel
beban_harian_kwh = st.sidebar.number_input("Target Kebutuhan Harian (kWh)", min_value=0.1, value=2.0, step=0.1)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🔆 Panel Surya")
jenis_panel = st.sidebar.selectbox("Jenis Panel", ["Monocrystalline", "Polycrystalline"])
panel_wp = st.sidebar.selectbox("Ukuran per Panel (Wp)", [50, 100, 200, 300, 400, 500, 550], index=4)
jumlah_panel_manual = st.sidebar.number_input("Jumlah Panel (Manual)", min_value=1, value=4)

# Hitung Total WP Aktual berdasarkan input manual user
total_wp_aktual = jumlah_panel_manual * panel_wp
harga_per_wp = 5000
biaya_panel = total_wp_aktual * harga_per_wp

st.sidebar.markdown("---")
st.sidebar.markdown("### 🔋 Baterai & Inverter")
target_volt = st.sidebar.selectbox("Voltase Sistem (V)", [12, 24, 48], index=1)
jenis_bat = st.sidebar.selectbox("Jenis Baterai", ["LiFePO4", "VRLA/Aki Gel", "Li-ion"])

# Default values baterai
if "LiFePO4" in jenis_bat: v_sel=3.2; ah_def=100; rp_def=450000; dod=0.8
elif "Li-ion" in jenis_bat: v_sel=3.7; ah_def=50; rp_def=35000; dod=0.8
else: v_sel=12.0; ah_def=100; rp_def=2000000; dod=0.5

v_sel_input = st.sidebar.number_input("Tegangan per Sel (V)", value=float(v_sel), step=0.1)
ah_sel_input = st.sidebar.number_input("Kapasitas per Sel (Ah)", value=int(ah_def), step=10)
rp_sel_input = st.sidebar.number_input("Harga per Sel (Rp)", value=int(rp_def), step=10000)

# Hitung Konfigurasi Baterai
seri_bat = math.ceil(target_volt / v_sel_input)
# Hitung kebutuhan paralel berdasarkan target kWh (sizing kasar)
kwh_needed_bat = beban_harian_kwh * 0.6 # Cadangan 60% kebutuhan harian
target_ah_total = (kwh_needed_bat * 1000) / target_volt / dod
paralel_bat = math.ceil(target_ah_total / ah_sel_input)
if paralel_bat < 1: paralel_bat = 1
total_sel = seri_bat * paralel_bat
kwh_baterai_total = (total_sel * v_sel_input * ah_sel_input) / 1000
biaya_baterai = total_sel * rp_sel_input
konfig_bat_str = f"{seri_bat}S {paralel_bat}P ({total_sel} sel)"

# Inverter & SCC
kapasitas_inv = st.sidebar.number_input("Kapasitas Inverter (Watt)", value=1000, step=500)
biaya_inv = kapasitas_inv * 2000 if "DC Only" not in tipe_sistem else 0

ampere_pv = total_wp_aktual / target_volt
scc_a = math.ceil(ampere_pv * 1.25 / 10) * 10
if scc_a < 20: scc_a = 20
biaya_scc = scc_a * 30000

biaya_instalasi = st.sidebar.number_input("Biaya Instalasi (Rp)", value=1500000, step=100000)
total_investasi = biaya_panel + biaya_baterai + biaya_inv + biaya_scc + biaya_instalasi

# ============================
#   3. SIDEBAR: INPUT SIMULASI (UPDATED)
# ============================
st.sidebar.markdown("---")
st.sidebar.markdown("### 🎮 Kontrol Simulasi Grafik")
st.sidebar.info("Atur parameter di bawah agar grafik terlihat hidup.")

# --- A. PENGATURAN MATAHARI ---
st.sidebar.markdown("**☀️ Waktu Penyinaran**")
col_sun1, col_sun2 = st.sidebar.columns(2)
jam_mulai_sinar = col_sun1.slider("Mulai (Jam)", 4, 10, 7, key="sun_start")
jam_selesai_sinar = col_sun2.slider("Selesai (Jam)", 14, 19, 17, key="sun_end")
intensitas_cahaya = st.sidebar.slider("Intensitas Puncak (%)", 10, 100, 90)
peak_irradiance = 1000 * (intensitas_cahaya / 100)

# --- B. PENGATURAN BEBAN & AWAL BATERAI (BARU) ---
st.sidebar.markdown("---")
st.sidebar.markdown("**🔌 Profil Beban & Baterai**")

# 1. Beban Standby (Agar baterai turun saat malam)
beban_standby = st.sidebar.number_input("Beban Standby/Malam (Watt)", value=50, step=10, help="Beban dasar 24 jam (Router, Kulkas, Standby Inverter)")

# 2. Level Awal Baterai (Agar titik mulai bisa diatur)
start_bat_persen = st.sidebar.slider("Level Awal Baterai (00:00)", 0, 100, 40, help="Sisa baterai dari hari sebelumnya")

# 3. Beban Siklus (Pompa/Mesin)
st.sidebar.caption("Beban Siklus Tambahan (cth: Pompa/Mesin Cuci)")
daya_beban_sim = st.sidebar.number_input("Daya Beban Siklus (Watt)", value=250, step=50)
waktu_nyala = st.sidebar.number_input("Durasi ON (Menit)", value=30, min_value=1)
waktu_mati = st.sidebar.number_input("Durasi OFF (Menit)", value=60, min_value=1)
jam_mulai_ops = st.sidebar.slider("Jam Mulai Operasi", 0, 23, 8)
jam_selesai_ops = st.sidebar.slider("Jam Selesai Operasi", 0, 23, 16)


# ============================
#   4. CORE SIMULATION ENGINE (UPDATED - DINAMIS)
# ============================
# Buat data per menit selama 24 jam
menit_dalam_hari = 1440
df = pd.DataFrame({
    'Jam_Float': np.linspace(0, 24, menit_dalam_hari),
    'Waktu_Str': pd.date_range("00:00", "23:59", freq="1min").strftime('%H:%M')
})

# A. Hitung Produksi Surya (Dengan Efek Awan/Noise)
def hitung_solar(row):
    jam = row['Jam_Float']
    
    # Tambahkan noise acak (95% - 105%) agar garis surya tidak terlalu mulus buatan
    noise_awan = np.random.uniform(0.95, 1.05)
    
    if jam_mulai_sinar < jam < jam_selesai_sinar:
        durasi = jam_selesai_sinar - jam_mulai_sinar
        posisi = (jam - jam_mulai_sinar) / durasi
        # Kurva Sinus
        factor = math.sin(posisi * math.pi) 
        # Output = Kapasitas Panel * Irradiance * Factor Sudut * Efficiency * Noise
        return total_wp_aktual * (peak_irradiance / 1000) * factor * 0.85 * noise_awan
    return 0

df['Produksi_W'] = df.apply(hitung_solar, axis=1)

# B. Hitung Beban Total (Standby + Siklus + Fluktuasi)
def hitung_beban(row):
    jam = row['Jam_Float']
    
    # 1. Cek Beban Siklus
    beban_siklus = 0
    is_active = False
    
    # Logika lintas hari (misal 18:00 - 06:00)
    if jam_mulai_ops < jam_selesai_ops:
        if jam_mulai_ops <= jam <= jam_selesai_ops: is_active = True
    else:
        if jam >= jam_mulai_ops or jam <= jam_selesai_ops: is_active = True
            
    if is_active:
        total_siklus = waktu_nyala + waktu_mati
        menit_sekarang = (jam * 60) % total_siklus
        if menit_sekarang < waktu_nyala: 
            beban_siklus = daya_beban_sim

    # 2. Total = Siklus + Standby
    total_load = beban_siklus + beban_standby
    
    # 3. Tambahkan Fluktuasi Realistis (Noise +/- 10 Watt)
    # Ini membuat grafik beban terlihat "bergerak" sedikit, tidak garis lurus mati
    noise_beban = np.random.randint(-10, 10) 
    final_load = total_load + noise_beban
    
    # Pastikan beban tidak minus gara-gara noise
    return max(0, final_load)

df['Beban_W'] = df.apply(hitung_beban, axis=1)

# C. Simulasi Baterai (Iteratif dengan Start Point Custom)
kapasitas_bat_wh = kwh_baterai_total * 1000

# MENGGUNAKAN INPUT USER UNTUK TITIK AWAL
current_wh = kapasitas_bat_wh * (start_bat_persen / 100) 

bat_level = []

for i in range(len(df)):
    prod = df.loc[i, 'Produksi_W']
    load = df.loc[i, 'Beban_W']
    
    # Energi dalam 1 menit (Watt-hour) = Watt / 60 menit
    net_energy_wh = (prod - load) / 60 
    
    current_wh += net_energy_wh
    
    # Batasan fisik baterai (Cut-off atas dan bawah)
    if current_wh > kapasitas_bat_wh: current_wh = kapasitas_bat_wh
    if current_wh < 0: current_wh = 0
    
    bat_level.append(current_wh)

df['Baterai_Wh'] = bat_level

# ============================
#   4. CORE SIMULATION ENGINE
# ============================
# Buat data per menit selama 24 jam
menit_dalam_hari = 1440
df = pd.DataFrame({
    'Jam_Float': np.linspace(0, 24, menit_dalam_hari),
    'Waktu_Str': pd.date_range("00:00", "23:59", freq="1min").strftime('%H:%M')
})

# A. Hitung Produksi Surya (Kurva Sinus Realistis)
def hitung_solar(row):
    jam = row['Jam_Float']
    # Cek apakah berada dalam rentang jam penyinaran
    if jam_mulai_sinar < jam < jam_selesai_sinar:
        durasi = jam_selesai_sinar - jam_mulai_sinar
        posisi = (jam - jam_mulai_sinar) / durasi
        # Gunakan sin(0 sampai pi) untuk membentuk kurva gunung
        factor = math.sin(posisi * math.pi) 
        # Asumsi efisiensi sistem 85%
        return total_wp_aktual * (peak_irradiance / 1000) * factor * 0.85
    return 0

df['Produksi_W'] = df.apply(hitung_solar, axis=1)

# B. Hitung Beban Siklus (Support Lintas Hari)
def hitung_beban(row):
    jam = row['Jam_Float']
    is_active = False
    # Logika untuk menangani jam operasional yang melewati tengah malam (contoh: 18:00 s/d 06:00)
    if jam_mulai_ops < jam_selesai_ops:
        if jam_mulai_ops <= jam <= jam_selesai_ops: is_active = True
    else:
        # Lintas hari: aktif jika > mulai ATAU < selesai
        if jam >= jam_mulai_ops or jam <= jam_selesai_ops: is_active = True
            
    if is_active:
        total_siklus = waktu_nyala + waktu_mati
        menit_sekarang = (jam * 60) % total_siklus
        if menit_sekarang < waktu_nyala: return daya_beban_sim
    return 0

df['Beban_W'] = df.apply(hitung_beban, axis=1)

# C. Simulasi Baterai (Iteratif)
kapasitas_bat_wh = kwh_baterai_total * 1000
current_wh = kapasitas_bat_wh * 0.5 # Mulai dari 50%
bat_level = []

for i in range(len(df)):
    prod = df.loc[i, 'Produksi_W']
    load = df.loc[i, 'Beban_W']
    # Energi dalam 1 menit = Watt / 60
    net_energy_wh = (prod - load) / 60 
    
    current_wh += net_energy_wh
    # Batasan fisik baterai (tidak bisa < 0 atau > kapasitas)
    if current_wh > kapasitas_bat_wh: current_wh = kapasitas_bat_wh
    if current_wh < 0: current_wh = 0
    bat_level.append(current_wh)

df['Baterai_Wh'] = bat_level


# ============================
#   5. TAMPILAN DASHBOARD UTAMA
# ============================
st.markdown(f"""<div class="title-container"><div class='main-title'>🔆 Kalkulator PLTS Pro</div><div class='sub-title'>Mode Simulasi Manual: {tipe_sistem}</div></div>""", unsafe_allow_html=True)

# Kartu Ringkasan Atas
c1, c2, c3, c4 = st.columns(4)
c1.markdown(f"<div class='card'><h3>⚡ Array Surya</h3><h2>{total_wp_aktual} Wp</h2><p>{jumlah_panel_manual}x {panel_wp}Wp ({jenis_panel})</p></div>", unsafe_allow_html=True)
c2.markdown(f"<div class='card'><h3>🔋 Bank Baterai</h3><h2>{kwh_baterai_total:.2f} kWh</h2><p>{konfig_bat_str} @ {target_volt}V</p></div>", unsafe_allow_html=True)
c3.markdown(f"<div class='card'><h3>💰 Total Investasi</h3><h2>{total_investasi/1e6:.1f} Jt</h2><p>Estimasi Biaya Awal</p></div>", unsafe_allow_html=True)
c4.markdown(f"<div class='card'><h3>🔄 Beban Simulasi</h3><h2>{daya_beban_sim} W</h2><p>Siklus: {waktu_nyala}m ON / {waktu_mati}m OFF</p></div>", unsafe_allow_html=True)

# ============================
#   6. GRAFIK & RINGKASAN HASIL (SINKRON)
# ============================
st.markdown("---")
st.markdown("<div class='card' style='text-align:left; margin-bottom:0px;'><h3>📈 Grafik Profil Energi Harian</h3></div>", unsafe_allow_html=True)

# Setup Matplotlib agar bersih
plt.rcParams.update({'font.size': 9, 'figure.facecolor': 'white', 'axes.facecolor': 'white', 'axes.edgecolor': '#ddd', 'text.color': '#333', 'axes.labelcolor': '#333', 'xtick.color': '#333', 'ytick.color': '#333', 'axes.grid': True, 'grid.alpha': 0.3, 'grid.color': '#eee'})

col_grafik, col_summary = st.columns([3, 1.2])

with col_grafik:
    fig, ax1 = plt.subplots(figsize=(10, 5))
    # Area Produksi Surya (Kuning)
    ax1.fill_between(df.index, df['Produksi_W'], color='#f1c40f', alpha=0.3)
    ax1.plot(df.index, df['Produksi_W'], color='#f39c12', linewidth=2, label='Produksi Surya (W)')
    # Garis Beban (Merah)
    ax1.plot(df.index, df['Beban_W'], color='#e74c3c', linewidth=2, label='Beban Siklus (W)')
    
    # Sumbu X
    tick_idx = np.linspace(0, 1439, 13); tick_lbl = [f"{int(h):02d}:00" for h in np.linspace(0, 24, 13)]
    ax1.set_xticks(tick_idx); ax1.set_xticklabels(tick_lbl)
    ax1.set_ylabel('Daya (Watt)', fontweight='bold'); ax1.set_xlabel('Jam (Waktu)', fontweight='bold')
    ax1.legend(loc='upper left', frameon=True, facecolor='white')

    # Sumbu Y Kedua (Baterai - Hijau)
    ax2 = ax1.twinx()
    ax2.plot(df.index, df['Baterai_Wh'], color='#2ecc71', linewidth=2, linestyle='--', label='Kapasitas Baterai (Wh)')
    ax2.set_ylabel('Energi Baterai (Wh)', color='#27ae60', fontweight='bold')
    ax2.tick_params(axis='y', labelcolor='#27ae60')
    ax2.set_ylim(bottom=0, top=kapasitas_bat_wh*1.1) # Agar grafik baterai tidak terlalu mepet atas
    
    st.pyplot(fig)

with col_summary:
    # MENGHITUNG RINGKASAN DARI DATA FRAME YANG SAMA DENGAN GRAFIK
    total_prod_kwh = df['Produksi_W'].sum() / 60 / 1000
    total_konsumsi_kwh = df['Beban_W'].sum() / 60 / 1000
    bat_akhir_wh = df['Baterai_Wh'].iloc[-1]
    bat_akhir_persen = (bat_akhir_wh / kapasitas_bat_wh) * 100 if kapasitas_bat_wh > 0 else 0
    
    st.markdown("#### 📊 Ringkasan Harian")
    st.info(f"⚡ **Total Produksi Surya:**\n# {total_prod_kwh:.2f} kWh")
    st.error(f"🔄 **Total Konsumsi Beban:**\n# {total_konsumsi_kwh:.2f} kWh")
    
    status_bat = "Normal"
    if bat_akhir_persen < 20: status_bat = "KRITIS (Low)"
    elif bat_akhir_persen > 95: status_bat = "Penuh"
    
    st.warning(f"🔋 **Status Baterai Akhir (24:00):**\n# {bat_akhir_wh/1000:.2f} kWh ({bat_akhir_persen:.0f}%)\nStatus: {status_bat}")
    st.caption("Data di atas sinkron dengan grafik di samping.")

# ============================
#   7. TABEL RAB
# ============================
st.markdown("<div class='card'><h3>🧾 Rincian Anggaran Biaya (RAB) Estimasi</h3>", unsafe_allow_html=True)
rows = f"""
<tr><td>Panel Surya</td><td>{jumlah_panel_manual}x {jenis_panel} {panel_wp}Wp</td><td>Rp {biaya_panel:,.0f}</td></tr>
<tr><td>Baterai</td><td>{total_sel}x Sel {jenis_bat} ({v_sel_input}V {ah_sel_input}Ah)</td><td>Rp {biaya_baterai:,.0f}</td></tr>
<tr><td>Inverter</td><td>{kapasitas_inv} Watt (Pure Sine Wave)</td><td>Rp {biaya_inv:,.0f}</td></tr>
<tr><td>SCC</td><td>MPPT {scc_a} Ampere</td><td>Rp {biaya_scc:,.0f}</td></tr>
<tr><td>Instalasi</td><td>Jasa, Mounting, Kabel, Proteksi</td><td>Rp {biaya_instalasi:,.0f}</td></tr>
<tr style='background:#eee;font-weight:bold'><td>TOTAL</td><td></td><td style='color:#0652DD'>Rp {total_investasi:,.0f}</td></tr>
"""
st.markdown(f"<table><thead><tr><th>Komponen</th><th>Spesifikasi</th><th>Total Harga</th></tr></thead><tbody>{rows}</tbody></table></div>", unsafe_allow_html=True)
