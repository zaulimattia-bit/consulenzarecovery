import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import json
import io
from datetime import datetime

# ==========================================
# CONFIGURAZIONE PAGINA
# ==========================================
st.set_page_config(
    page_title="Recovery Advisory Suite — Consulenza Recovery Multi-Sport",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS per tema dark elegante (allineato alla versione Web)
st.markdown("""
<style>
    .main { background-color: #0c1214; }
    .stApp { background-color: #0c1214; color: #edf3f5; }
    
    /* Metric Card Styling */
    div[data-testid="stMetricValue"] { font-family: 'Instrument Sans', sans-serif; font-weight: 600; }
    
    .status-r1 { background-color: rgba(135, 214, 155, 0.15); color: #87d69b; border: 1px solid #87d69b; padding: 4px 12px; border-radius: 6px; font-weight: 600; text-align: center; }
    .status-r2 { background-color: rgba(232, 185, 84, 0.15); color: #e8b954; border: 1px solid #e8b954; padding: 4px 12px; border-radius: 6px; font-weight: 600; text-align: center; }
    .status-r3 { background-color: rgba(242, 116, 116, 0.15); color: #f27474; border: 1px solid #f27474; padding: 4px 12px; border-radius: 6px; font-weight: 600; text-align: center; }
    
    .report-card {
        background-color: #152024;
        border: 1px solid #213138;
        border-radius: 10px;
        padding: 20px;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# GESTIONE STATO & DATI PREDEFINITI
# ==========================================
DEFAULT_ATHLETES = [
    {
        "id": "ath_1",
        "name": "Pilota #01 (Motorsport)",
        "sport": "Motorsport",
        "chrono": "Intermedio (MEQ 50)",
        "tz": -6.0,
        "sleep": 5,
        "soreness": 7,
        "energy": 5,
        "jetlag": 8,
        "gi": 5,
        "hrvZ": -1.62,
        "cho": 7.8,
        "na": 2650,
        "notes": "Post-trasferta: ridurre carico cervicale pomeridiano, pasto a basso residuo 3h prima della sessione, reintegro sodio frazionato.",
        "history": [58, 64, 71, 74]
    },
    {
        "id": "ath_2",
        "name": "Atleta #02 (Endurance)",
        "sport": "Ciclismo",
        "chrono": "Mattutino (MEQ 68)",
        "tz": -2.0,
        "sleep": 8,
        "soreness": 4,
        "energy": 8,
        "jetlag": 2,
        "gi": 8,
        "hrvZ": 0.35,
        "cho": 6.4,
        "na": 1900,
        "notes": "Ottima tolleranza: mantenere finestra di sonno regolare e idratazione isotonica.",
        "history": [38, 41, 36, 34]
    },
    {
        "id": "ath_3",
        "name": "Atleta #03 (Calcio)",
        "sport": "Calcio",
        "chrono": "Serale (MEQ 31)",
        "tz": 0.0,
        "sleep": 6,
        "soreness": 6,
        "energy": 6,
        "jetlag": 1,
        "gi": 6,
        "hrvZ": -0.92,
        "cho": 6.8,
        "na": 2100,
        "notes": "Moderata fatica neuromuscolare post-match: focus su mobilità, sonno N3 e stop caffeina 8h prima.",
        "history": [49, 53, 57, 55]
    }
]

if "athletes" not in st.session_state:
    st.session_state.athletes = DEFAULT_ATHLETES

if "consultant" not in st.session_state:
    st.session_state.consultant = "Dott. Mattia — Fisioterapia & Recovery"

if "phase" not in st.session_state:
    st.session_state.phase = "Trasferta Intercontinentale (−6h)"

if "selected_id" not in st.session_state:
    st.session_state.selected_id = "ath_1"

# ==========================================
# FUNZIONI DI CALCOLO & UTILITY
# ==========================================
def compute_stress(ath):
    subj = ((10 - ath["sleep"]) + ath["soreness"] + (10 - ath["energy"]) + ath["jetlag"] + (10 - ath["gi"])) * 1.65
    hrv_pen = abs(ath["hrvZ"] + 0.8) * 10 if ath["hrvZ"] < -1.0 else 0
    tz_pen = min(12, abs(ath["tz"]) * 1.4)
    score = max(15, min(95, int(round(subj * 0.55 + hrv_pen + tz_pen))))
    
    if score >= 68 or ath["hrvZ"] <= -1.5:
        status, label, cls = "R3", "R3 VETO / SCARICO", "status-r3"
    elif score >= 46 or ath["hrvZ"] <= -0.8:
        status, label, cls = "R2", "R2 ATTENZIONE", "status-r2"
    else:
        status, label, cls = "R1", "R1 OTTIMALE", "status-r1"
        
    gi_pct = max(20, min(98, ath["gi"] * 10))
    return {
        "score": score,
        "status": status,
        "label": label,
        "cls": cls,
        "giPct": gi_pct
    }

def get_active_athlete():
    for a in st.session_state.athletes:
        if a["id"] == st.session_state.selected_id:
            return a
    return st.session_state.athletes[0]

# ==========================================
# SIDEBAR / CONFIGURAZIONE GENERALE
# ==========================================
st.sidebar.title("⚡ Recovery Advisory")
st.sidebar.markdown("**Suite Operativa Multi-Sport**")
st.sidebar.markdown("---")

# Selezione Atleta Attivo
athlete_options = {a["id"]: f"{a['name']} ({a['sport']})" for a in st.session_state.athletes}
selected_id = st.sidebar.selectbox(
    "Atleta Selezionato",
    options=list(athlete_options.keys()),
    format_func=lambda x: athlete_options[x],
    index=list(athlete_options.keys()).index(st.session_state.selected_id) if st.session_state.selected_id in athlete_options else 0
)
st.session_state.selected_id = selected_id

st.session_state.phase = st.sidebar.selectbox(
    "Contesto Operativo",
    options=[
        "Trasferta Intercontinentale (−6h)",
        "Gara Notturna / Clima Caldo",
        "Microciclo Carico Alto",
        "Recupero / Reset"
    ],
    index=["Trasferta Intercontinentale (−6h)", "Gara Notturna / Clima Caldo", "Microciclo Carico Alto", "Recupero / Reset"].index(st.session_state.phase) if st.session_state.phase in ["Trasferta Intercontinentale (−6h)", "Gara Notturna / Clima Caldo", "Microciclo Carico Alto", "Recupero / Reset"] else 0
)

st.session_state.consultant = st.sidebar.text_input(
    "Consulente / Firma",
    value=st.session_state.consultant
)

active_ath = get_active_athlete()
active_metrics = compute_stress(active_ath)

st.sidebar.markdown("---")
st.sidebar.markdown(f"**Stato Attuale:**")
st.sidebar.markdown(f"<div class='{active_metrics['cls']}'>{active_metrics['label']} · Score: {active_metrics['score']}</div>", unsafe_allow_html=True)

st.sidebar.markdown("---")
# Export Data
st.sidebar.subheader("📥 Esportazione Dati")

# CSV Export
csv_rows = []
for a in st.session_state.athletes:
    m = compute_stress(a)
    csv_rows.append({
        "Atleta": a["name"],
        "Disciplina": a["sport"],
        "Cronotipo": a["chrono"],
        "Delta_Fuso_h": a["tz"],
        "Indice_Stress": m["score"],
        "HRV_Z": a["hrvZ"],
        "Comfort_GI_Pct": m["giPct"],
        "CHO_g_kg": a["cho"],
        "Sodio_mg": a["na"],
        "Stato": m["status"]
    })
df_export = pd.DataFrame(csv_rows)
csv_buffer = df_export.to_csv(index=False).encode('utf-8')

st.sidebar.download_button(
    label="📄 Esporta CSV Roster",
    data=csv_buffer,
    file_name="recovery_advisory_roster.csv",
    mime="text/csv"
)

# JSON Export
json_data = {
    "consultant": st.session_state.consultant,
    "phase": st.session_state.phase,
    "athletes": st.session_state.athletes
}
json_buffer = json.dumps(json_data, indent=2).encode('utf-8')

st.sidebar.download_button(
    label="💾 Backup JSON System",
    data=json_buffer,
    file_name="recovery_advisory_backup.json",
    mime="application/json"
)

# ==========================================
# INTESTAZIONE PRINCIPALE
# ==========================================
st.title("🏃‍♂️ Dashboard Operativa di Recovery Atletico")
st.caption("Gestione roster atleti, check-in giornaliero, piano cronobiologico e report operativo 1 pagina.")

# TABS PRINCIPALI
tab1, tab2, tab3, tab4 = st.tabs([
    "1 · Roster & Semaforo",
    "2 · Check-In Atleta",
    "3 · Report Operativo (1 Pagina)",
    "4 · Pacchetti & GDPR"
])

# ==========================================
# TAB 1: ROSTER & SEMAFORO
# ==========================================
with tab1:
    # KPI Row
    k1, k2, k3, k4 = st.columns(4)
    
    r1_cnt = sum(1 for a in st.session_state.athletes if compute_stress(a)["status"] == "R1")
    r2_cnt = sum(1 for a in st.session_state.athletes if compute_stress(a)["status"] == "R2")
    r3_cnt = sum(1 for a in st.session_state.athletes if compute_stress(a)["status"] == "R3")
    
    k1.metric("Atleti Monitorati", len(st.session_state.athletes), "Roster Attivo")
    k2.metric("Pronti (R1)", r1_cnt, "Carico pieno")
    k3.metric("Attenzione (R2)", r2_cnt, "Modulazione")
    k4.metric("Veto / Scarico (R3)", r3_cnt, "Intervento prioritario")
    
    st.markdown("---")
    
    # Roster Table
    st.subheader("📋 Tabella Roster")
    
    table_data = []
    for a in st.session_state.athletes:
        m = compute_stress(a)
        table_data.append({
            "ID": a["id"],
            "Atleta": a["name"],
            "Disciplina": a["sport"],
            "Cronotipo": a["chrono"],
            "Indice Stress": m["score"],
            "HRV Z-Score": f"{'+' if a['hrvZ'] >= 0 else ''}{a['hrvZ']:.2f} σ",
            "Comfort GI": f"{m['giPct']}%",
            "Δ Fuso": f"{'+' if a['tz'] > 0 else ''}{a['tz']}h",
            "Stato": m["label"]
        })
    
    df_roster = pd.DataFrame(table_data)
    st.dataframe(
        df_roster.drop(columns=["ID"]),
        use_container_width=True,
        hide_index=True
    )
    
    # Aggiungi un nuovo atleta demo
    if st.button("+ Aggiungi Nuovo Atleta Demo"):
        new_idx = len(st.session_state.athletes) + 1
        new_id = f"ath_{int(datetime.now().timestamp())}"
        st.session_state.athletes.append({
            "id": new_id,
            "name": f"Atleta #0{new_idx}",
            "sport": "Multi-Sport",
            "chrono": "Intermedio (MEQ 50)",
            "tz": 0.0,
            "sleep": 7,
            "soreness": 5,
            "energy": 7,
            "jetlag": 2,
            "gi": 7,
            "hrvZ": -0.2,
            "cho": 6.0,
            "na": 1800,
            "notes": "Baseline iniziale da calibrare dopo 3 giorni di check-in.",
            "history": [45, 44, 42]
        })
        st.session_state.selected_id = new_id
        st.rerun()

    st.markdown("---")
    
    # Grafici
    col_g1, col_g2 = st.columns(2)
    
    with col_g1:
        st.subheader("🎯 Prontezza Multidimensionale")
        m_curr = compute_stress(active_ath)
        
        categories = ['Sonno', 'Scarico Muscolare', 'Energia', 'Anti-JetLag', 'Comfort GI']
        values = [
            active_ath['sleep'] * 10,
            (11 - active_ath['soreness']) * 10,
            active_ath['energy'] * 10,
            (11 - active_ath['jetlag']) * 10,
            m_curr['giPct']
        ]
        
        fig_radar = go.Figure()
        fig_radar.add_trace(go.Scatterpolar(
            r=values + [values[0]],
            theta=categories + [categories[0]],
            fill='toself',
            name=active_ath['name'],
            line_color='#63c7d6',
            fillcolor='rgba(99,199,214,0.2)'
        ))
        fig_radar.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            showlegend=True,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color="#edf3f5")
        )
        st.plotly_chart(fig_radar, use_container_width=True)

    with col_g2:
        st.subheader("📈 Trend Storico Indice Stress")
        hist = active_ath.get("history", [m_curr["score"]])
        labels = [f"T-{len(hist) - 1 - i}" for i in range(len(hist))]
        
        fig_line = px.line(
            x=labels,
            y=hist,
            markers=True,
            labels={"x": "Rilevazione", "y": "Indice Stress (0-100)"},
            title=f"Storico per {active_ath['name']}"
        )
        fig_line.update_traces(line_color="#87d69b", line_width=3)
        fig_line.update_layout(
            yaxis_range=[0, 100],
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color="#edf3f5")
        )
        st.plotly_chart(fig_line, use_container_width=True)

# ==========================================
# TAB 2: CHECK-IN ATLETA
# ==========================================
with tab2:
    st.subheader(f"📝 Registra Check-In per: {active_ath['name']}")
    st.caption("Modifica i dati biometrici e percettivi. Il semaforo e il report si aggiornano all'istante.")
    
    with st.form("checkin_form"):
        c1, c2, c3 = st.columns(3)
        
        with c1:
            name_val = st.text_input("Nome / Sigla Atleta", value=active_ath["name"])
            sport_val = st.text_input("Disciplina Sportiva", value=active_ath["sport"])
            chrono_val = st.selectbox(
                "Cronotipo (MEQ)",
                options=["Mattutino (MEQ 68)", "Intermedio (MEQ 50)", "Serale (MEQ 31)"],
                index=["Mattutino (MEQ 68)", "Intermedio (MEQ 50)", "Serale (MEQ 31)"].index(active_ath["chrono"]) if active_ath["chrono"] in ["Mattutino (MEQ 68)", "Intermedio (MEQ 50)", "Serale (MEQ 31)"] else 1
            )
            tz_val = st.number_input("Δ Fuso Orario (h)", value=float(active_ath["tz"]), step=0.5)
            
        with c2:
            sleep_val = st.slider("Qualità Sonno (1–10)", 1, 10, int(active_ath["sleep"]))
            soreness_val = st.slider("Dolenzia / Carico Percepito (1–10)", 1, 10, int(active_ath["soreness"]))
            energy_val = st.slider("Energia Mentale (1–10)", 1, 10, int(active_ath["energy"]))
            jetlag_val = st.slider("Jet-Lag Percepito (1–10)", 1, 10, int(active_ath["jetlag"]))

        with c3:
            gi_val = st.slider("Comfort GI (1–10)", 1, 10, int(active_ath["gi"]))
            hrvz_val = st.number_input("HRV Z-Score (σ)", value=float(active_ath["hrvZ"]), step=0.05)
            cho_val = st.number_input("Target CHO (g/kg)", value=float(active_ath["cho"]), step=0.2)
            na_val = st.number_input("Sodio Giorno (mg)", value=int(active_ath["na"]), step=50)

        notes_val = st.text_area(
            "Note Cliniche & Indicazioni Specifiche per il Report",
            value=active_ath["notes"],
            help="Es. Ridurre carico cervicale nel pomeriggio; pasto a basso residuo 3h prima della sessione."
        )

        btn_save = st.form_submit_button("💾 Salva Aggiornamento Check-In")

        if btn_save:
            active_ath["name"] = name_val
            active_ath["sport"] = sport_val
            active_ath["chrono"] = chrono_val
            active_ath["tz"] = tz_val
            active_ath["sleep"] = sleep_val
            active_ath["soreness"] = soreness_val
            active_ath["energy"] = energy_val
            active_ath["jetlag"] = jetlag_val
            active_ath["gi"] = gi_val
            active_ath["hrvZ"] = hrvz_val
            active_ath["cho"] = cho_val
            active_ath["na"] = na_val
            active_ath["notes"] = notes_val
            
            # Recalculate stress score & update history
            m_new = compute_stress(active_ath)
            history = active_ath.get("history", [])
            history.append(m_new["score"])
            active_ath["history"] = history[-5:] # mantieni ultimi 5
            
            st.success("✅ Check-in aggiornato con successo! Passa alla scheda Report Operativo per visualizzare i risultati.")
            st.rerun()

# ==========================================
# TAB 3: REPORT OPERATIVO (1 PAGINA)
# ==========================================
with tab3:
    st.subheader("📄 Report Operativo Giornaliero (Pronto per Export / Stampa)")
    
    rep_ath = get_active_athlete()
    rep_m = compute_stress(rep_ath)
    
    st.markdown(f"""
    <div class="report-card">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #213138; padding-bottom: 12px; margin-bottom: 15px;">
            <div>
                <div style="font-family: monospace; font-size: 0.8rem; color: #94a8b0;">RECOVERY ADVISORY · SCHEDA OPERATIVA GIORNALIERA</div>
                <h2 style="margin: 4px 0 0 0; color: #63c7d6;">Report Operativo — {rep_ath['name']}</h2>
                <p style="margin: 4px 0 0 0; font-size: 0.9rem; color: #edf3f5;">
                    <strong>Disciplina:</strong> {rep_ath['sport']} | 
                    <strong>Cronotipo:</strong> {rep_ath['chrono']} | 
                    <strong>Contesto:</strong> {st.session_state.phase}
                </p>
            </div>
            <div style="text-align: right;">
                <div class="{rep_m['cls']}">{rep_m['label']}</div>
                <div style="font-family: monospace; font-size: 0.8rem; color: #94a8b0; margin-top: 6px;">Data: {datetime.now().strftime('%d/%m/%Y')}</div>
            </div>
        </div>

        <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 20px;">
            <div style="background-color: #111a1e; padding: 10px; border-radius: 6px; border: 1px solid #213138;">
                <div style="font-family: monospace; font-size: 0.75rem; color: #94a8b0;">INDICE STRESS</div>
                <div style="font-size: 1.5rem; font-weight: bold; color: #edf3f5;">{rep_m['score']}/100</div>
            </div>
            <div style="background-color: #111a1e; padding: 10px; border-radius: 6px; border: 1px solid #213138;">
                <div style="font-family: monospace; font-size: 0.75rem; color: #94a8b0;">HRV Z-SCORE</div>
                <div style="font-size: 1.5rem; font-weight: bold; color: #edf3f5;">{'+' if rep_ath['hrvZ'] >= 0 else ''}{rep_ath['hrvZ']:.2f} σ</div>
            </div>
            <div style="background-color: #111a1e; padding: 10px; border-radius: 6px; border: 1px solid #213138;">
                <div style="font-family: monospace; font-size: 0.75rem; color: #94a8b0;">COMFORT GI</div>
                <div style="font-size: 1.5rem; font-weight: bold; color: #edf3f5;">{rep_m['giPct']}%</div>
            </div>
            <div style="background-color: #111a1e; padding: 10px; border-radius: 6px; border: 1px solid #213138;">
                <div style="font-family: monospace; font-size: 0.75rem; color: #94a8b0;">Δ FUSO ATTIVO</div>
                <div style="font-size: 1.5rem; font-weight: bold; color: #edf3f5;">{'+' if rep_ath['tz'] > 0 else ''}{rep_ath['tz']}h</div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # Sezioni prescrittive
    light_rec = "Fototerapia pomeridiana/serale (phase delay) + occhiali blue-blocker al risveglio." if rep_ath['tz'] <= -3 else ("Luce intensa al risveglio (phase advance) + riduzione luce serale." if rep_ath['tz'] >= 3 else "Esposizione luce naturale standard per ancoraggio circadiano.")
    gi_rec = "buona" if rep_ath['gi'] >= 7 else ("moderata (ridurre fibre/grassi pre-sessione)" if rep_ath['gi'] >= 5 else "critica (regime leggero / liquido)")
    
    action_rec = "<strong>Veto / Scarico:</strong> eliminare carichi massimali e privilegiare recupero vagale." if rep_m['status'] == "R3" else ("<strong>Modulazione:</strong> ridurre volume accessorio e monitorare HRV domani." if rep_m['status'] == "R2" else "<strong>Via libera:</strong> mantenere piano previsto con controllo post-sessione.")

    col_r1, col_r2 = st.columns(2)
    with col_r1:
        st.markdown(f"""
        <div style="background-color: #111a1e; padding: 15px; border-radius: 6px; border: 1px solid #213138; margin-bottom: 15px;">
            <h4 style="margin-top:0; color:#63c7d6;">1. Finestre Cronobiologiche (Luce / Sonno)</h4>
            <ul>
                <li><strong>Luce:</strong> {light_rec}</li>
                <li><strong>Sonno / Jet-Lag:</strong> qualità {rep_ath['sleep']}/10 · jet-lag percepito {rep_ath['jetlag']}/10.</li>
                <li><strong>Caffeina:</strong> cut-off 8h prima dell'orario target di addormentamento.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col_r2:
        st.markdown(f"""
        <div style="background-color: #111a1e; padding: 15px; border-radius: 6px; border: 1px solid #213138; margin-bottom: 15px;">
            <h4 style="margin-top:0; color:#63c7d6;">2. Nutrizione, Idratazione & GI</h4>
            <ul>
                <li><strong>Carboidrati:</strong> {rep_ath['cho']} g/kg modulati su intensità sessione.</li>
                <li><strong>Sodio / Idratazione:</strong> {rep_ath['na']} mg sodio stimati; frazionare assunzione.</li>
                <li><strong>Tolleranza GI:</strong> {gi_rec}.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(f"""
    <div style="background-color: #111a1e; padding: 15px; border-radius: 6px; border: 1px solid #213138; margin-bottom: 15px;">
        <h4 style="margin-top:0; color:#87d69b;">3. Azioni Prioritarie (Prossime 24h)</h4>
        <ul>
            <li>{action_rec}</li>
            <li>Compilare check-in mattutino entro 60 min dal risveglio.</li>
            <li>Verificare idratazione e comfort GI 90 min prima dell'attività.</li>
        </ul>
    </div>
    
    <div style="background-color: #111a1e; padding: 15px; border-radius: 6px; border: 1px solid #213138; margin-bottom: 15px;">
        <h4 style="margin-top:0; color:#e8b954;">4. Note Consulente & Indicazioni Carico</h4>
        <p style="margin-bottom:0;">{rep_ath['notes'] if rep_ath['notes'] else 'Nessuna nota aggiuntiva.'}</p>
    </div>
    
    <div style="display: flex; justify-content: space-between; font-size: 0.8rem; color: #94a8b0; border-top: 1px solid #213138; padding-top: 10px;">
        <span>Consulente: <strong>{st.session_state.consultant}</strong></span>
        <span>Strumento di supporto al monitoraggio e recovery (non dispositivo medico diagnostico).</span>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# TAB 4: PACCHETTI & GDPR
# ==========================================
with tab4:
    st.subheader("💼 Pacchetti Consulenza & Conformità GDPR")
    
    p1, p2, p3 = st.columns(3)
    
    with p1:
        st.markdown("""
        <div style="background-color: #152024; border: 1px solid #213138; border-radius: 8px; padding: 15px;">
            <div style="font-family: monospace; font-size: 0.75rem; color: #94a8b0;">SPRINT TRASFERTA (14 GIORNI)</div>
            <h3 style="margin: 5px 0; color: #63c7d6;">Jet-Lag & Gara</h3>
            <div style="font-size: 1.2rem; font-weight: bold; color: #87d69b; margin-bottom: 10px;">Su preventivo / Sprint</div>
            <p style="font-size: 0.85rem; color: #94a8b0;">
                Piano circadiano pre-partenza, finestre luce/melatonina, protocollo GI-idratazione e report giornaliero 1 pagina.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with p2:
        st.markdown("""
        <div style="background-color: #152024; border: 1px solid #213138; border-radius: 8px; padding: 15px;">
            <div style="font-family: monospace; font-size: 0.75rem; color: #94a8b0;">MONITORAGGIO CONTINUATIVO</div>
            <h3 style="margin: 5px 0; color: #63c7d6;">Recovery Mensile</h3>
            <div style="font-size: 1.2rem; font-weight: bold; color: #87d69b; margin-bottom: 10px;">Canone ricorrente</div>
            <p style="font-size: 0.85rem; color: #94a8b0;">
                Check-in quotidiano, analisi trend HRV/carico, revisione settimanale con staff tecnico e aggiustamento soglie.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with p3:
        st.markdown("""
        <div style="background-color: #152024; border: 1px solid #213138; border-radius: 8px; padding: 15px;">
            <div style="font-family: monospace; font-size: 0.75rem; color: #94a8b0;">TEAM / ACCADEMIA</div>
            <h3 style="margin: 5px 0; color: #63c7d6;">Advisory Staff</h3>
            <div style="font-size: 1.2rem; font-weight: bold; color: #87d69b; margin-bottom: 10px;">Pacchetto multi-atleta</div>
            <p style="font-size: 0.85rem; color: #94a8b0;">
                Dashboard roster condivisa, procedure standard di veto/scarico (R3) e briefing pre-evento.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.warning("""
    **🔒 Nota Privacy & Perimetro Operativo (GDPR):**  
    I dati biometrici e i sintomi GI sono trattati come dati sensibili/sanitari solo previo consenso informato dell'atleta. 
    Usa la funzione **Backup JSON** per archiviare i dati in locale o su cartella cifrata del tuo studio, e mantieni esplicita la distinzione tra consulenza di recovery e diagnosi medica.
    """)
