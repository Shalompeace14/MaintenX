import random
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ==========================================
# MaintenX | Equipment Care & Reliability
# ==========================================
st.set_page_config(page_title="MaintenX | Asset Care", page_icon="⚙️", layout="wide")

st.markdown("""
<style>
:root {
    --ink: #12263a; --muted: #64788b; --brand: #176b87; --brand-dark: #12485f;
    --mint: #27a886; --line: #dce6ec; --surface: #ffffff; --canvas: #f3f7fa;
}
.stApp { background: radial-gradient(ellipse at 8% 0%, #e0eff5 0, transparent 34%), var(--canvas); color: var(--ink); }
[data-testid="stAppViewContainer"] { background: transparent; }
[data-testid="stHeader"] { background: rgba(243,247,250,.84); }
.block-container { max-width: 1500px; padding: 1.4rem 2rem 3rem; }
h1,h2,h3,h4 { color: var(--ink); letter-spacing: -.035em; }
.brand-row { display:flex; align-items:center; gap:.9rem; margin:.1rem 0 .15rem; }
.brand-mark { display:grid; place-items:center; width:3rem; height:3rem; border-radius:15px; color:white; font-size:1.55rem; background:linear-gradient(145deg,#12485f,#2585a0); box-shadow:0 9px 22px #12485f35; transition:transform .2s ease, box-shadow .2s ease; }
.brand-mark:hover { transform:translateY(-3px) rotate(-7deg); box-shadow:0 13px 26px #12485f45; }
.brand-name { font-size:2rem; font-weight:800; letter-spacing:-.055em; color:var(--ink); line-height:1.05; }
.brand-sub { color:var(--muted); font-size:.88rem; margin-top:.3rem; }
.topline { display:flex; justify-content:space-between; align-items:center; gap:1rem; padding:.85rem 1rem; margin:.9rem 0 1rem; border:1px solid var(--line); border-radius:16px; background:rgba(255,255,255,.82); box-shadow:0 6px 20px #173a5010; }
.topline-label { color:var(--muted); font-size:.78rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; }
.topline-date { color:var(--ink); font-weight:650; }
div[role="radiogroup"][aria-label="MENU"] { display:flex; flex-wrap:wrap; gap:.42rem; padding:.5rem; border:1px solid var(--line); border-radius:15px; background:rgba(255,255,255,.82); box-shadow:0 6px 20px #173a500c; }
div[role="radiogroup"][aria-label="MENU"] button[data-variant="pills"] { border:1px solid transparent !important; border-radius:10px; color:#465d70 !important; background:transparent !important; font-weight:650; transition:all .18s ease; }
div[role="radiogroup"][aria-label="MENU"] button[data-variant="pills"]:hover { background:#e9f3f6 !important; color:var(--brand-dark) !important; transform:translateY(-1px); }
div[role="radiogroup"][aria-label="MENU"] button[data-variant="pills"][data-selected="true"] { background:linear-gradient(135deg,var(--brand-dark),var(--brand)) !important; color:#fff !important; box-shadow:0 4px 11px #176b8735; }
[data-testid="stMetric"] { min-height:118px; padding:1.05rem 1.15rem; border:1px solid var(--line); border-top:3px solid var(--brand); border-radius:15px; background:linear-gradient(145deg,#fff,#fbfdfe); box-shadow:0 6px 18px #18394d0b; transition:transform .2s ease, box-shadow .2s ease; }
[data-testid="stMetric"]:hover { transform:translateY(-3px); box-shadow:0 12px 25px #18394d16; }
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] { color:var(--ink) !important; }
[data-testid="stMetricDelta"] { color:var(--muted) !important; }
@keyframes button-press {
    0% { transform: scale(1); }
    55% { transform: scale(.95); }
    100% { transform: scale(1); }
}
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button { border-radius:10px; font-weight:650; transition:transform .16s ease, box-shadow .16s ease; }
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover { transform:translateY(-2px); box-shadow:0 7px 17px #173a5020; }
div[data-testid="stBaseButton-primary"] button { background:linear-gradient(135deg,var(--brand-dark),var(--brand)) !important; border-color:var(--brand) !important; color:white !important; }
[data-testid="stTabs"] button[role="tab"] { color:var(--muted); font-weight:650; }
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] { color:var(--brand-dark); border-bottom-color:var(--brand); }
[data-testid="stDataFrame"], [data-testid="stPlotlyChart"], [data-testid="stForm"] { border-radius:14px; }
[data-testid="stProgress"] > div > div { background:linear-gradient(90deg,var(--brand),var(--mint)); }
[data-testid="stAlert"] { border-radius:12px; }
hr { border-color:var(--line); }
.section-kicker { color:var(--brand); font-size:.76rem; font-weight:800; letter-spacing:.11em; text-transform:uppercase; margin-bottom:-.55rem; }
.page-intro { color:var(--muted); margin-top:-.6rem; margin-bottom:1.2rem; }
[data-testid="stExpander"] { border:1px solid var(--line); border-radius:12px; background:rgba(255,255,255,.72); }
@media (max-width: 720px) { .block-container { padding:1rem 1rem 2rem; } .brand-name { font-size:1.7rem; } .topline { align-items:flex-start; flex-direction:column; } }
@media (prefers-reduced-motion: reduce) { *,*::before,*::after { animation-duration:.01ms !important; transition-duration:.01ms !important; scroll-behavior:auto !important; } }
</style>
""", unsafe_allow_html=True)

# ==========================================
# Session data and shared helpers
# ==========================================
if "equipment" not in st.session_state:
    st.session_state.equipment = []
if "maintenance" not in st.session_state:
    st.session_state.maintenance = []

STATUS_OPTIONS = ["Operational", "Needs Repair", "Under Maintenance"]
ICONS = {"Machine": "⚙️", "Mechanical Tool": "🔧", "Electrical Equipment": "⚡", "Vehicle": "🚜", "Other": "◇"}
NAV_ICONS = {
    "Dashboard": "▦", "Equipment Management": "⚙", "Maintenance Records": "🔧",
    "Live Monitoring": "◉", "Engineering Tools": "∑", "Reports & Export": "▤", "About the Team": "ⓘ"
}


def get_equipment():
    return pd.DataFrame(st.session_state.equipment)


def get_maintenance():
    return pd.DataFrame(st.session_state.maintenance)


def due_equipment(df):
    if df.empty:
        return df.copy()
    return df[df["next_maintenance"] <= date.today().isoformat()].copy()


def total_expenses(df):
    return 0.0 if df.empty else float(df["cost"].sum())


def currency(amount):
    return f"₱{amount:,.2f}"


def next_id(items, key):
    return max((item[key] for item in items), default=0) + 1


def status_style(value):
    return {
        "Operational": "background-color:#e4f4ed;color:#216648",
        "Needs Repair": "background-color:#fff0ee;color:#a23f36",
        "Under Maintenance": "background-color:#eaf1f7;color:#365a78",
    }.get(value, "")


def load_sample_data():
    today = date.today()
    samples = [
        ("CNC Lathe Machine", "Machine", "Machine Shop A", "Operational", -20, 10),
        ("Hydraulic Press 50T", "Machine", "Fabrication Bay", "Needs Repair", -45, -3),
        ("Air Compressor", "Machine", "Utility Room", "Operational", -10, 20),
        ("Diesel Generator 100kVA", "Electrical Equipment", "Power House", "Under Maintenance", -30, 2),
        ("Centrifugal Pump P-101", "Machine", "Pump Station", "Operational", -15, 15),
        ("Forklift FL-02", "Vehicle", "Warehouse", "Operational", -60, -5),
        ("Torque Wrench Set", "Mechanical Tool", "Tool Crib", "Operational", -5, 25),
        ("Belt Conveyor Motor", "Electrical Equipment", "Assembly Line", "Needs Repair", -40, 0),
    ]
    st.session_state.equipment = [
        {"id": i + 1, "name": name, "category": category, "location": location, "status": status,
         "last_maintenance": (today + timedelta(days=last)).isoformat(),
         "next_maintenance": (today + timedelta(days=next_due)).isoformat()}
        for i, (name, category, location, status, last, next_due) in enumerate(samples)
    ]
    records = [
        (1, 20, "Preventive", "Spindle lubrication, belt check", 3500.0),
        (2, 45, "Corrective", "Hydraulic seal replacement", 12500.0),
        (4, 30, "Inspection", "Fuel filter and coolant inspection", 2200.0),
        (5, 15, "Preventive", "Bearing greasing, alignment check", 1800.0),
        (6, 60, "Corrective", "Brake pad replacement", 6400.0),
    ]
    st.session_state.maintenance = [
        {"record_id": i + 1, "equipment_id": eid, "equipment": samples[eid - 1][0],
         "maintenance_date": (today - timedelta(days=age)).isoformat(),
         "next_maintenance": (today + timedelta(days=30)).isoformat(), "type": kind,
         "description": desc, "cost": cost, "status_after": "Operational"}
        for i, (eid, age, kind, desc, cost) in enumerate(records)
    ]


def gauge(title, value, max_value, unit, warn, danger):
    color = "#24a47f" if value < warn else "#e2a72e" if value < danger else "#d95757"
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value, title={"text": title, "font": {"size": 15}},
        number={"suffix": unit, "valueformat": ".1f", "font": {"size": 25}},
        gauge={"axis": {"range": [0, max_value], "tickcolor": "#718598"},
               "bar": {"color": color}, "bgcolor": "#edf3f6", "bordercolor": "#d9e3e9",
               "steps": [{"range": [0, max_value], "color": "#edf3f6"}]}
    ))
    fig.update_layout(height=230, margin=dict(l=18, r=18, t=55, b=8), paper_bgcolor="rgba(0,0,0,0)", font={"color": "#12263a"})
    return fig


# ==========================================
# App shell and navigation
# ==========================================
st.markdown("<div class='brand-row'><span class='brand-mark'>⚙</span><div><div class='brand-name'>MaintenX</div><div class='brand-sub'>Asset care, maintenance planning & reliability</div></div></div>", unsafe_allow_html=True)
st.markdown(f"<div class='topline'><span class='topline-label'>Equipment operations</span><span class='topline-date'>📅 {date.today().strftime('%A, %B %d, %Y')}</span></div>", unsafe_allow_html=True)
page = st.pills("MENU", list(NAV_ICONS), selection_mode="single", default="Dashboard",
                format_func=lambda label: f"{NAV_ICONS[label]}  {label}", label_visibility="collapsed", required=True, width="stretch")
st.divider()
if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"), icon="✅")

# ==========================================
# Dashboard
# ==========================================
if page == "Dashboard":
    st.markdown("<div class='section-kicker'>Overview</div>", unsafe_allow_html=True)
    st.header("Operations dashboard")
    st.markdown("<div class='page-intro'>A clear snapshot of asset health, service schedules, and maintenance spend.</div>", unsafe_allow_html=True)
    equipment_df, maintenance_df = get_equipment(), get_maintenance()
    if equipment_df.empty:
        st.info("Your equipment workspace is ready. Load sample records to preview the dashboard, or register your assets in Equipment Management.")
        if st.button("🧰  Load sample workspace", type="primary"):
            load_sample_data()
            st.session_state.flash = "Sample equipment and maintenance history loaded."
            st.rerun()
    else:
        total = len(equipment_df)
        operational = int((equipment_df["status"] == "Operational").sum())
        repair_count = int((equipment_df["status"] == "Needs Repair").sum())
        due_count = len(due_equipment(equipment_df))
        a, b, c, d = st.columns(4)
        a.metric("Total assets", total, help="All registered equipment")
        b.metric("Operational", operational, f"{operational / total:.0%} of fleet")
        c.metric("Needs attention", repair_count, "Review" if repair_count else "All clear", delta_color="inverse")
        d.metric("Maintenance due", due_count, "Action required" if due_count else "On schedule", delta_color="inverse")
        st.divider()
        left, right = st.columns(2)
        with left:
            st.subheader("Asset condition")
            fig = px.pie(equipment_df, names="status", hole=.62, color="status", color_discrete_map={"Operational":"#27a886", "Needs Repair":"#d95757", "Under Maintenance":"#5682a2"})
            fig.update_traces(textposition="inside", textinfo="percent")
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#12263a", legend_title_text="", margin=dict(t=18,b=10,l=10,r=10))
            st.plotly_chart(fig, width="stretch")
        with right:
            st.subheader("Maintenance spend by asset")
            if maintenance_df.empty:
                st.info("Add maintenance records to see cost trends.")
            else:
                costs = maintenance_df.groupby("equipment", as_index=False)["cost"].sum().sort_values("cost", ascending=True)
                fig = px.bar(costs, x="cost", y="equipment", orientation="h", color_discrete_sequence=["#2585a0"])
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#12263a", xaxis_title="Maintenance cost (₱)", yaxis_title="", margin=dict(l=8,r=12,t=16,b=10))
                st.plotly_chart(fig, width="stretch")
        st.subheader("Upcoming service health")
        cols = st.columns(3)
        for index, row in equipment_df.iterrows():
            days = (date.fromisoformat(row["next_maintenance"]) - date.today()).days
            progress = max(0, min(100, int(days / 30 * 100)))
            with cols[index % 3].container(border=True):
                st.markdown(f"**{ICONS.get(row['category'], '🧰')} {row['name']}**")
                st.caption(f"{row['location']}  ·  {row['status']}")
                st.progress(progress / 100, text="OVERDUE" if days < 0 else f"{days} days until service")
        st.subheader("Maintenance alerts")
        overdue = due_equipment(equipment_df)
        if not overdue.empty:
            st.warning(f"{len(overdue)} asset(s) have reached their scheduled service date.")
            st.dataframe(overdue, width="stretch", hide_index=True)
        else:
            st.success("All service schedules are currently on track.")
        st.metric("Lifetime maintenance spend", currency(total_expenses(maintenance_df)))

# ==========================================
# Equipment management
# ==========================================
elif page == "Equipment Management":
    st.markdown("<div class='section-kicker'>Asset register</div>", unsafe_allow_html=True)
    st.header("Equipment management")
    st.markdown("<div class='page-intro'>Register assets, keep condition data current, and manage your equipment list.</div>", unsafe_allow_html=True)
    register_tab, list_tab = st.tabs(["＋  Register equipment", "▤  Equipment register"])
    with register_tab:
        with st.form("equipment_form", border=True):
            st.subheader("Add an asset")
            c1, c2 = st.columns(2)
            name = c1.text_input("Equipment name", placeholder="e.g. CNC Lathe Machine")
            category = c2.selectbox("Category", list(ICONS.keys()))
            location = c1.text_input("Location", placeholder="e.g. Machine Shop A")
            status = c2.selectbox("Current condition", STATUS_OPTIONS)
            last_date = c1.date_input("Last maintenance", value=date.today())
            next_date = c2.date_input("Next scheduled maintenance", value=date.today() + timedelta(days=30))
            save = st.form_submit_button("Register equipment", type="primary", width="stretch")
            if save:
                if not name.strip():
                    st.error("Please enter an equipment name.")
                elif not location.strip():
                    st.error("Please enter an equipment location.")
                elif next_date < last_date:
                    st.error("Next maintenance cannot be earlier than the last maintenance date.")
                else:
                    st.session_state.equipment.append({"id": next_id(st.session_state.equipment, "id"), "name": name.strip(), "category": category, "location": location.strip(), "status": status, "last_maintenance": last_date.isoformat(), "next_maintenance": next_date.isoformat()})
                    st.session_state.flash = "Equipment registered successfully."
                    st.rerun()
    with list_tab:
        equipment_df = get_equipment()
        if equipment_df.empty:
            st.info("No equipment registered yet. Add your first asset using the Register equipment tab.")
        else:
            search_col, filter_col = st.columns([1.2, 1])
            search = search_col.text_input("Search by equipment name", placeholder="Type to filter…")
            filters = filter_col.multiselect("Condition", STATUS_OPTIONS, default=STATUS_OPTIONS)
            filtered = equipment_df[equipment_df["name"].str.contains(search, case=False, na=False, regex=False) & equipment_df["status"].isin(filters)]
            st.dataframe(filtered.style.map(status_style, subset=["status"]), width="stretch", hide_index=True)
            st.caption(f"Showing {len(filtered)} of {len(equipment_df)} assets")
            with st.expander("🔧  Update asset condition"):
                ids = equipment_df["id"].tolist()
                selected = st.selectbox("Asset", ids, format_func=lambda value: equipment_df.loc[equipment_df["id"] == value, "name"].iloc[0], key="update_asset")
                new_status = st.selectbox("New condition", STATUS_OPTIONS, key="new_equipment_status")
                if st.button("Save condition"):
                    for asset in st.session_state.equipment:
                        if asset["id"] == selected:
                            asset["status"] = new_status
                            break
                    st.session_state.flash = "Equipment condition updated."
                    st.rerun()
            with st.expander("🗑️  Remove an asset"):
                selected_delete = st.selectbox("Asset to remove", ids, format_func=lambda value: equipment_df.loc[equipment_df["id"] == value, "name"].iloc[0], key="delete_asset")
                confirm = st.checkbox("I understand that this action also removes its maintenance records.")
                if st.button("Delete asset", type="secondary", disabled=not confirm):
                    st.session_state.equipment = [asset for asset in st.session_state.equipment if asset["id"] != selected_delete]
                    st.session_state.maintenance = [row for row in st.session_state.maintenance if row["equipment_id"] != selected_delete]
                    st.session_state.flash = "Asset and related records deleted."
                    st.rerun()

# ==========================================
# Maintenance records
# ==========================================
elif page == "Maintenance Records":
    st.markdown("<div class='section-kicker'>Service history</div>", unsafe_allow_html=True)
    st.header("Maintenance records")
    st.markdown("<div class='page-intro'>Capture completed work and keep each asset’s service schedule up to date.</div>", unsafe_allow_html=True)
    equipment_df = get_equipment()
    if equipment_df.empty:
        st.warning("Register equipment or load the sample workspace before creating maintenance records.")
    else:
        with st.form("maintenance_form", border=True):
            st.subheader("Log maintenance activity")
            ids = equipment_df["id"].tolist()
            c1, c2 = st.columns(2)
            selected_id = c1.selectbox("Equipment", ids, format_func=lambda value: equipment_df.loc[equipment_df["id"] == value, "name"].iloc[0])
            maintenance_date = c2.date_input("Work date", value=date.today())
            maintenance_type = c1.selectbox("Work type", ["Preventive", "Corrective", "Inspection"])
            next_date = c2.date_input("Next scheduled maintenance", value=date.today() + timedelta(days=30))
            description = st.text_area("Work performed", placeholder="Describe the inspection, repair, or service performed…")
            c1, c2 = st.columns(2)
            cost = c1.number_input("Total cost (₱)", min_value=0.0, value=0.0, step=100.0)
            condition = c2.selectbox("Condition after maintenance", STATUS_OPTIONS)
            save = st.form_submit_button("Save maintenance record", type="primary", width="stretch")
            if save:
                if not description.strip():
                    st.error("Please provide a description of the work performed.")
                elif next_date < maintenance_date:
                    st.error("The next service date cannot be earlier than the maintenance date.")
                else:
                    equipment_name = equipment_df.loc[equipment_df["id"] == selected_id, "name"].iloc[0]
                    st.session_state.maintenance.append({"record_id": next_id(st.session_state.maintenance, "record_id"), "equipment_id": selected_id, "equipment": equipment_name, "maintenance_date": maintenance_date.isoformat(), "next_maintenance": next_date.isoformat(), "type": maintenance_type, "description": description.strip(), "cost": cost, "status_after": condition})
                    for asset in st.session_state.equipment:
                        if asset["id"] == selected_id:
                            asset["last_maintenance"] = maintenance_date.isoformat()
                            asset["next_maintenance"] = next_date.isoformat()
                            asset["status"] = condition
                            break
                    st.session_state.flash = "Maintenance record saved and asset schedule updated."
                    st.rerun()
    st.divider()
    st.subheader("Maintenance history")
    records = get_maintenance()
    if records.empty:
        st.info("No maintenance history is available yet.")
    else:
        st.dataframe(records.sort_values("maintenance_date", ascending=False), width="stretch", hide_index=True)
        st.caption(f"{len(records)} service record(s) · Total spend: {currency(total_expenses(records))}")

# ==========================================
# Live monitoring
# ==========================================
elif page == "Live Monitoring":
    st.markdown("<div class='section-kicker'>Sensor overview</div>", unsafe_allow_html=True)
    st.header("Live equipment monitoring")
    st.markdown("<div class='page-intro'>Simulated sensor readings refresh automatically every two seconds. Values are for demonstration only.</div>", unsafe_allow_html=True)
    equipment_df = get_equipment()
    if equipment_df.empty:
        st.warning("Load sample equipment from the Dashboard or register an asset to begin monitoring.")
    else:
        machine = st.selectbox("Monitored asset", equipment_df["name"], label_visibility="collapsed")
        st.caption(f"Selected asset: **{machine}**  ·  🟢 Monitoring active")
        @st.fragment(run_every=2)
        def live_panel():
            temperature, pressure = random.uniform(55, 110), random.uniform(2, 9)
            vibration, rpm = random.uniform(.5, 8), random.uniform(900, 1800)
            columns = st.columns(4)
            readings = [("Temperature", temperature, 130, " °C", 85, 100), ("Pressure", pressure, 12, " bar", 7, 9), ("Vibration", vibration, 10, " mm/s", 4.5, 7), ("Speed", rpm, 2200, " RPM", 1700, 2000)]
            for col, reading in zip(columns, readings):
                col.plotly_chart(gauge(*reading), width="stretch", key=f"gauge_{reading[0]}")
            if temperature > 100 or vibration > 7:
                st.error(f"🚨 Critical reading for {machine}. Stop equipment and inspect immediately.")
            elif temperature > 85 or vibration > 4.5:
                st.warning(f"⚠️ Elevated readings detected for {machine}. Schedule an inspection.")
            else:
                st.success(f"✅ {machine} readings are within the normal operating range.")
        live_panel()

# ==========================================
# Engineering tools
# ==========================================
elif page == "Engineering Tools":
    st.markdown("<div class='section-kicker'>Reliability calculations</div>", unsafe_allow_html=True)
    st.header("Engineering tools")
    st.markdown("<div class='page-intro'>Quick planning calculators for reliability, availability, and maintenance cost.</div>", unsafe_allow_html=True)
    reliability_tab, cost_tab = st.tabs(["MTBF & availability", "Maintenance cost"])
    with reliability_tab:
        c1, c2, c3 = st.columns(3)
        hours = c1.number_input("Operating hours", min_value=1.0, value=1000.0)
        failures = c2.number_input("Number of failures", min_value=1, value=4)
        repair = c3.number_input("Average repair time (hours)", min_value=.1, value=6.0)
        mtbf = hours / failures
        availability = mtbf / (mtbf + repair)
        x, y = st.columns(2)
        x.metric("Mean time between failures", f"{mtbf:,.1f} h")
        y.metric("Estimated availability", f"{availability:.1%}")
        st.caption("Availability estimate = MTBF ÷ (MTBF + average repair time).")
    with cost_tab:
        c1, c2, c3 = st.columns(3)
        labor_hours = c1.number_input("Labor hours", min_value=0.0, value=4.0)
        rate = c2.number_input("Labor rate (₱/hour)", min_value=0.0, value=250.0)
        parts = c3.number_input("Parts cost (₱)", min_value=0.0, value=1500.0)
        st.metric("Estimated total maintenance cost", currency(labor_hours * rate + parts))

# ==========================================
# Reports and export
# ==========================================
elif page == "Reports & Export":
    st.markdown("<div class='section-kicker'>Data & reporting</div>", unsafe_allow_html=True)
    st.header("Reports and exports")
    st.markdown("<div class='page-intro'>Review your current records and export clean CSV files for further analysis.</div>", unsafe_allow_html=True)
    equipment_df, maintenance_df = get_equipment(), get_maintenance()
    e1, e2, e3 = st.columns(3)
    e1.metric("Registered assets", len(equipment_df))
    e2.metric("Maintenance records", len(maintenance_df))
    e3.metric("Total maintenance spend", currency(total_expenses(maintenance_df)))
    tab_assets, tab_history = st.tabs(["Equipment", "Maintenance history"])
    with tab_assets:
        if equipment_df.empty:
            st.info("There are no equipment records to export.")
        else:
            st.dataframe(equipment_df, width="stretch", hide_index=True)
            st.download_button("⬇  Download equipment CSV", equipment_df.to_csv(index=False).encode("utf-8"), "maintenx_equipment.csv", "text/csv")
    with tab_history:
        if maintenance_df.empty:
            st.info("There are no maintenance records to export.")
        else:
            st.dataframe(maintenance_df, width="stretch", hide_index=True)
            st.download_button("⬇  Download maintenance CSV", maintenance_df.to_csv(index=False).encode("utf-8"), "maintenx_maintenance.csv", "text/csv")

# ==========================================
# About
# ==========================================
elif page == "About the Team":
    st.markdown("<div class='section-kicker'>About the project</div>", unsafe_allow_html=True)
    st.header("MaintenX")
    st.markdown("<div class='page-intro'>Equipment Maintenance Monitoring and Management System</div>", unsafe_allow_html=True)
    st.write("MaintenX helps teams monitor equipment condition, plan maintenance schedules, record repair activities, and track maintenance expenses in one clear workspace.")
    st.divider()
    left, right = st.columns(2)
    with left:
        st.subheader("Project information")
        st.write("**Course:** BES 212 – Computer Fundamentals and Programming")
        st.write("**Project:** Python and Streamlit Engineering Mini-System")
        st.write("**System:** MaintenX")
    with right:
        st.subheader("Development team")
        st.write("Menchy M. Tumboy")
        st.write("Marv Thomas Shalom B. Cuarenta")
        st.write("Friz Ivan P. Estoria")
    st.divider()
    st.caption("MaintenX · Built with Python and Streamlit")
