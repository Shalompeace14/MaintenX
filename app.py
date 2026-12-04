import time
import random
from datetime import date, timedelta

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ==========================================
# 1. PAGE CONFIGURATION + STYLE EFFECTS
# ==========================================

st.set_page_config(
    page_title="MaintenX",
    page_icon="⚙️",
    layout="wide"
)

st.markdown("""
<style>
:root {
    --navy: #18324b;
    --blue: #2f6f9f;
    --blue-soft: #e5eef6;
    --slate: #536779;
    --line: #d3dee8;
}

.stApp {
    background:
        radial-gradient(ellipse at top left, rgba(204, 222, 237, .65), transparent 42%),
        linear-gradient(145deg, #f3f6f9 0%, #e8eef3 55%, #f5f7f9 100%);
    color: var(--navy);
}

[data-testid="stAppViewContainer"] {
    background: transparent;
}

[data-testid="stHeader"] {
    background: rgba(243, 246, 249, .82);
}

.block-container {
    max-width: 1480px;
    padding-top: 1.6rem;
    padding-bottom: 3rem;
}

h1, h2, h3, h4 {
    color: var(--navy);
    letter-spacing: -.025em;
}

.brand-header {
    display: flex;
    align-items: center;
    gap: .85rem;
    margin: .15rem 0 .35rem;
}

.brand-header h1 {
    margin: 0;
    color: var(--navy);
    font-size: 2rem;
    font-weight: 750;
    letter-spacing: -.04em;
}

.brand-icon {
    display: grid;
    width: 2.8rem;
    height: 2.8rem;
    place-items: center;
    border: 1px solid rgba(255,255,255,.55);
    border-radius: 13px;
    background: linear-gradient(145deg, #244f73, #397da8);
    box-shadow: 0 5px 13px rgba(24, 50, 75, .2);
    color: #fff;
    font-size: 1.55rem;
    transition: transform .2s ease, box-shadow .2s ease;
}

.brand-icon:hover {
    transform: translateY(-2px) rotate(-8deg);
    box-shadow: 0 8px 17px rgba(24, 50, 75, .25);
}

[data-testid="stCaptionContainer"] {
    color: var(--slate);
}

div[data-testid="stMetric"] {
    min-height: 112px;
    padding: 1rem 1.15rem;
    border: 1px solid var(--line);
    border-top: 4px solid var(--blue);
    border-radius: 14px;
    background: linear-gradient(145deg, #fff, #f7f9fb);
    box-shadow: 0 5px 16px rgba(35, 61, 83, .07);
    transition: transform .2s ease, box-shadow .2s ease;
}

div[data-testid="stMetric"] label,
div[data-testid="stMetric"] [data-testid="stMetricValue"],
div[data-testid="stMetric"] [data-testid="stMetricLabel"] {
    color: var(--navy);
}

div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
    color: var(--slate);
}

div[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 10px 24px rgba(35, 61, 83, .13);
}

div[role="radiogroup"][aria-label="MENU"] {
    display: flex;
    flex-wrap: wrap;
    gap: .35rem;
    padding: .45rem;
    border: 1px solid var(--line);
    border-radius: 14px;
    background: rgba(255, 255, 255, .76);
    box-shadow: 0 4px 13px rgba(35, 61, 83, .05);
}

div[role="radiogroup"][aria-label="MENU"] button[data-variant="pills"] {
    border-radius: 9px;
    border: 1px solid var(--line) !important;
    background: #fff !important;
    color: var(--navy) !important;
    transition: background .16s ease, color .16s ease, transform .16s ease;
}

div[role="radiogroup"][aria-label="MENU"] button[data-variant="pills"]:hover {
    background: var(--blue-soft) !important;
    color: var(--navy) !important;
}

div[role="radiogroup"][aria-label="MENU"] button[data-variant="pills"][data-selected="true"] {
    border-color: var(--blue) !important;
    background: var(--blue) !important;
    color: #fff !important;
}

.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
    border-radius: 9px;
    border-color: #b7c8d7;
    transition: transform .16s ease, box-shadow .16s ease, border-color .16s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-1px);
    border-color: var(--blue);
    box-shadow: 0 5px 14px rgba(35, 83, 121, .15);
}

div[data-testid="stBaseButton-primary"] button {
    border-color: #2f6f9f;
    background: #2f6f9f !important;
    color: #fff !important;
}

[data-testid="stAlert"],
[data-testid="stAlertContainer"],
[data-testid^="stAlertContent"] {
    border: 1px solid #d2e0eb;
    border-left: 4px solid #397da8;
    border-radius: 11px;
    background: #eaf1f6 !important;
    color: var(--navy) !important;
}

[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
[data-testid^="stAlertContent"] p {
    color: var(--navy) !important;
}

div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
    background: transparent !important;
    color: var(--slate) !important;
}

[data-testid="stTabs"] button[role="tab"] {
    color: var(--slate);
}

[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    color: var(--navy);
    border-bottom-color: var(--blue);
}

[data-testid="stDataFrame"],
[data-testid="stPlotlyChart"],
[data-testid="stForm"] {
    border-radius: 12px;
}

[data-testid="stProgress"] > div > div {
    background: var(--blue);
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: .01ms !important;
        transition-duration: .01ms !important;
    }
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. INITIALIZE SESSION STATE
# ==========================================

if "equipment" not in st.session_state:
    st.session_state.equipment = []

if "maintenance" not in st.session_state:
    st.session_state.maintenance = []

STATUS_OPTIONS = ["Operational", "Needs Repair", "Under Maintenance"]

ICONS = {
    "Machine": "⚙",
    "Mechanical Tool": "🔧",
    "Electrical Equipment": "ϟ",
    "Vehicle": "▰",
    "Other": "◇"
}

# ==========================================
# 3. CUSTOM FUNCTIONS
# ==========================================

def get_equipment():
    return pd.DataFrame(st.session_state.equipment)


def get_maintenance():
    return pd.DataFrame(st.session_state.maintenance)


def get_due_equipment(df):
    if df.empty:
        return df.copy()
    today = date.today().isoformat()
    return df[df["next_maintenance"] <= today].copy()


def calculate_total_expenses(df):
    if df.empty:
        return 0.0
    return float(df["cost"].sum())


def format_currency(amount):
    return f"₱{amount:,.2f}"


def next_id(items, key):
    if not items:
        return 1
    return max(item[key] for item in items) + 1


def color_status(val):
    colors = {
        "Operational": "background-color: #e4f1eb; color: #245c43",
        "Needs Repair": "background-color: #f8e7e7; color: #873a3a",
        "Under Maintenance": "background-color: #e8eff5; color: #365a78",
    }
    return colors.get(val, "")


def load_sample_data():
    t = date.today()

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
        {
            "id": i + 1,
            "name": n,
            "category": c,
            "location": l,
            "status": s,
            "last_maintenance": (t + timedelta(days=a)).isoformat(),
            "next_maintenance": (t + timedelta(days=b)).isoformat()
        }
        for i, (n, c, l, s, a, b) in enumerate(samples)
    ]

    records = [
        (1, 20, "Preventive", "Spindle lubrication, belt check", 3500.0),
        (2, 45, "Corrective", "Hydraulic seal replacement", 12500.0),
        (4, 30, "Inspection", "Fuel filter and coolant inspection", 2200.0),
        (5, 15, "Preventive", "Bearing greasing, alignment check", 1800.0),
        (6, 60, "Corrective", "Brake pad replacement", 6400.0),
    ]

    st.session_state.maintenance = [
        {
            "record_id": i + 1,
            "equipment_id": e,
            "equipment": samples[e - 1][0],
            "maintenance_date": (t - timedelta(days=d)).isoformat(),
            "next_maintenance": (t + timedelta(days=30)).isoformat(),
            "type": ty,
            "description": desc,
            "cost": cost,
            "status_after": "Operational"
        }
        for i, (e, d, ty, desc, cost) in enumerate(records)
    ]


def gauge(title, value, max_v, unit, warn, danger):
    color = "#2ecc71" if value < warn else "#f1c40f" if value < danger else "#e74c3c"
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={"text": title},
        number={"suffix": unit, "valueformat": ".1f"},
        gauge={
            "axis": {
                "range": [0, max_v],
                "tickcolor": "#64788a"
            },
            "bar": {"color": color},
            "bgcolor": "#e9eff4",
            "bordercolor": "#cbd7e1",
            "steps": [{"range": [0, max_v], "color": "#e9eff4"}]
        }
    ))
    fig.update_layout(
        height=240,
        margin=dict(l=20, r=20, t=60, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": "#18324b"}
    )
    return fig

# ==========================================
# 4. HEADER AND TOP NAVIGATION
# ==========================================

st.markdown("<div class='brand-header'><span class='brand-icon'>⚙</span>"
"<h1>MaintenX</h1></div>",
unsafe_allow_html=True
)
st.caption("Mechanical Equipment Maintenance & Monitoring | BES 212 Engineering Mini-System")

NAV_ICONS = {
    "Dashboard": "▦",
    "Equipment Management": "⚙",
    "Maintenance Records": "🔧",
    "Live Monitoring": "◉",
    "Engineering Tools": "∑",
    "Reports & Export": "▤",
    "About the Team": "ⓘ"
}

page = st.pills(
    "MENU",
    list(NAV_ICONS),
    selection_mode="single",
    default="Dashboard",
    format_func=lambda label: f"{NAV_ICONS[label]}  {label}",
    label_visibility="collapsed",
    required=True,
    width="stretch"
)

st.divider()

# show a message saved before a rerun
if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"), icon="✅")

# ==========================================
# 5. DASHBOARD
# ==========================================

if page == "Dashboard":

    st.header("Dashboard")
    st.write("Equipment Maintenance Monitoring and Management System")

    equipment_df = get_equipment()
    maintenance_df = get_maintenance()

    if equipment_df.empty:

        st.info("No equipment yet. Load sample data to explore the system.")

        if st.button("🧰 Load Sample Equipment", type="primary"):
            with st.spinner("Loading equipment..."):
                time.sleep(0.8)
                load_sample_data()
            st.balloons()
            st.session_state.flash = "Sample equipment loaded!"
            st.rerun()

    else:

        total = len(equipment_df)
        operational = int((equipment_df["status"] == "Operational").sum())
        needs_repair = int((equipment_df["status"] == "Needs Repair").sum())
        due = len(get_due_equipment(equipment_df))

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("▦ Total Equipment", total)
        c2.metric(
            "✓ Operational",
            operational,
            f"{operational / total:.0%} availability"
        )
        c3.metric(
            "⚠ Needs Repair",
            needs_repair,
            delta="attention" if needs_repair else None,
            delta_color="inverse"
        )
        c4.metric(
            "◷ Maintenance Due",
            due,
            delta="overdue" if due else None,
            delta_color="inverse"
        )

        st.divider()

        left, right = st.columns(2)

        with left:
            st.subheader("Equipment Status")
            fig = px.pie(
                equipment_df,
                names="status",
                hole=0.5,
                color="status",
                color_discrete_map={
                    "Operational": "#3d8b68",
                    "Needs Repair": "#c65c63",
                    "Under Maintenance": "#6485a0"
                }
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#18324b",
                legend_title_text=""
            )
            st.plotly_chart(fig, width="stretch")

        with right:
            st.subheader("Maintenance Cost per Equipment")
            if maintenance_df.empty:
                st.info("No cost data yet.")
            else:
                cost = maintenance_df.groupby(
                    "equipment", as_index=False
                )["cost"].sum()
                fig = px.bar(
                    cost,
                    x="equipment",
                    y="cost",
                    color_discrete_sequence=["#397da8"]
                )
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#18324b",
                    xaxis_title="Equipment",
                    yaxis_title="Maintenance cost (₱)",
                    margin=dict(l=12, r=12, t=24, b=12)
                )
                st.plotly_chart(fig, width="stretch")

        st.subheader("Equipment Health (days to next maintenance)")

        cols = st.columns(3)

        for i, row in equipment_df.iterrows():
            days = (
                date.fromisoformat(row["next_maintenance"]) - date.today()
            ).days
            health = max(0, min(100, int(days / 30 * 100)))

            with cols[i % 3].container(border=True):
                st.markdown(
                    f"**{ICONS.get(row['category'], '🧰')} {row['name']}**"
                )
                st.caption(f"{row['location']} • {row['status']}")
                st.progress(
                    health / 100,
                    text="⚠️ OVERDUE" if days < 0 else f"{days} days left"
                )

        st.subheader("Maintenance Alerts")

        due_equipment = get_due_equipment(equipment_df)

        if len(due_equipment) > 0:
            st.warning(
                "Some equipment has reached its scheduled maintenance date."
            )
            st.dataframe(due_equipment, width="stretch")
        else:
            st.success("No overdue maintenance schedules.")

        st.divider()

        st.metric(
            "💰 Total Maintenance Expenses",
            format_currency(calculate_total_expenses(maintenance_df))
        )

# ==========================================
# 6. EQUIPMENT MANAGEMENT
# ==========================================

elif page == "Equipment Management":

    st.header("Equipment Management")
    st.write("Register and monitor your equipment.")

    tab1, tab2 = st.tabs(["📋 Register Equipment", "📊 Registered Equipment"])

    with tab1:

        with st.form("equipment_form"):

            st.subheader("Register New Equipment")

            name = st.text_input("Equipment Name")

            category = st.selectbox(
                "Equipment Category",
                list(ICONS.keys())
            )

            location = st.text_input("Equipment Location")

            status = st.selectbox("Equipment Condition", STATUS_OPTIONS)

            last_date = st.date_input(
                "Last Maintenance Date",
                value=date.today()
            )

            next_date = st.date_input(
                "Next Maintenance Date",
                value=date.today() + timedelta(days=30)
            )

            save = st.form_submit_button("Register Equipment")

            if save:

                if not name.strip():
                    st.error("Please enter an equipment name.")

                elif not location.strip():
                    st.error("Please enter an equipment location.")

                elif next_date < last_date:
                    st.error(
                        "Next maintenance date cannot be "
                        "earlier than the last maintenance date."
                    )

                else:
                    with st.spinner("Saving equipment..."):
                        time.sleep(0.6)
                        st.session_state.equipment.append({
                            "id": next_id(st.session_state.equipment, "id"),
                            "name": name.strip(),
                            "category": category,
                            "location": location.strip(),
                            "status": status,
                            "last_maintenance": last_date.isoformat(),
                            "next_maintenance": next_date.isoformat()
                        })

                    st.balloons()
                    st.session_state.flash = "Equipment registered!"
                    st.rerun()

    with tab2:

        equipment_df = get_equipment()

        if equipment_df.empty:
            st.info("No equipment has been registered yet.")

        else:

            col_a, col_b = st.columns(2)

            search = col_a.text_input("🔍 Search equipment")

            status_filter = col_b.multiselect(
                "Filter by status",
                STATUS_OPTIONS,
                default=STATUS_OPTIONS
            )

            filtered = equipment_df[
                equipment_df["name"].str.contains(
                    search, case=False, na=False, regex=False
                )
                & equipment_df["status"].isin(status_filter)
            ]

            st.dataframe(
                filtered.style.map(color_status, subset=["status"]),
                width="stretch"
            )

            with st.expander("🔧 Update Equipment Status"):

                equipment_ids = equipment_df["id"].tolist()

                selected_id = st.selectbox(
                    "Select Equipment",
                    equipment_ids,
                    format_func=lambda x: (
                        equipment_df.loc[
                            equipment_df["id"] == x, "name"
                        ].iloc[0]
                    )
                )

                new_status = st.selectbox(
                    "New Equipment Status",
                    STATUS_OPTIONS,
                    key="new_equipment_status"
                )

                if st.button("Update Status"):
                    for item in st.session_state.equipment:
                        if item["id"] == selected_id:
                            item["status"] = new_status
                            break

                    st.session_state.flash = "Equipment status updated!"
                    st.rerun()

            with st.expander("🗑️ Delete Equipment"):

                delete_id = st.selectbox(
                    "Select equipment to delete",
                    equipment_ids,
                    format_func=lambda x: (
                        equipment_df.loc[
                            equipment_df["id"] == x, "name"
                        ].iloc[0]
                    ),
                    key="delete_equipment_id"
                )

                confirm_delete = st.checkbox(
                    "Also delete this equipment's maintenance records."
                )

                if st.button(
                    "Delete Equipment",
                    type="secondary",
                    disabled=not confirm_delete
                ):
                    st.session_state.equipment = [
                        e for e in st.session_state.equipment
                        if e["id"] != delete_id
                    ]
                    st.session_state.maintenance = [
                        record
                        for record in st.session_state.maintenance
                        if record["equipment_id"] != delete_id
                    ]
                    st.session_state.flash = "Equipment deleted."
                    st.rerun()

# ==========================================
# 7. MAINTENANCE RECORDS
# ==========================================

elif page == "Maintenance Records":

    st.header("Maintenance and Repair Records")

    equipment_df = get_equipment()

    if equipment_df.empty:

        st.warning(
            "Please register equipment (or load sample data on the "
            "Dashboard) before adding maintenance records."
        )

    else:

        with st.form("maintenance_form"):

            st.subheader("Add Maintenance Record")

            equipment_ids = equipment_df["id"].tolist()

            selected_id = st.selectbox(
                "Select Equipment",
                equipment_ids,
                format_func=lambda x: (
                    equipment_df.loc[
                        equipment_df["id"] == x, "name"
                    ].iloc[0]
                )
            )

            maintenance_date = st.date_input(
                "Maintenance Date",
                value=date.today()
            )

            next_date = st.date_input(
                "Next Scheduled Maintenance",
                value=date.today() + timedelta(days=30)
            )

            maintenance_type = st.selectbox(
                "Maintenance Type",
                ["Preventive", "Corrective", "Inspection"]
            )

            description = st.text_area("Description of Work Performed")

            cost = st.number_input(
                "Maintenance Cost (₱)",
                min_value=0.0,
                value=0.0,
                step=100.0
            )

            condition = st.selectbox(
                "Equipment Status After Maintenance",
                STATUS_OPTIONS
            )

            save_record = st.form_submit_button("Save Maintenance Record")

            if save_record:

                if not description.strip():
                    st.error("Please provide a maintenance description.")

                elif next_date < maintenance_date:
                    st.error(
                        "Next maintenance cannot be earlier "
                        "than the maintenance date."
                    )

                else:
                    with st.spinner("Saving record..."):
                        time.sleep(0.8)

                        equipment_name = equipment_df.loc[
                            equipment_df["id"] == selected_id, "name"
                        ].iloc[0]

                        st.session_state.maintenance.append({
                            "record_id": next_id(
                                st.session_state.maintenance, "record_id"
                            ),
                            "equipment_id": selected_id,
                            "equipment": equipment_name,
                            "maintenance_date": maintenance_date.isoformat(),
                            "next_maintenance": next_date.isoformat(),
                            "type": maintenance_type,
                            "description": description.strip(),
                            "cost": cost,
                            "status_after": condition
                        })

                        # update equipment information
                        for item in st.session_state.equipment:
                            if item["id"] == selected_id:
                                item["last_maintenance"] = maintenance_date.isoformat()
                                item["next_maintenance"] = next_date.isoformat()
                                item["status"] = condition
                                break

                    st.balloons()
                    st.session_state.flash = "Maintenance record saved!"
                    st.rerun()

    st.divider()

    st.subheader("Maintenance History")

    maintenance_df = get_maintenance()

    if not maintenance_df.empty:
        st.dataframe(maintenance_df, width="stretch")
    else:
        st.info("No maintenance records available.")

# ==========================================
# 8. LIVE MONITORING
# ==========================================

elif page == "Live Monitoring":

    st.header("📡 Live Equipment Monitoring")
    st.caption("Simulated sensor readings, refreshing every 2 seconds.")

    equipment_df = get_equipment()

    if equipment_df.empty:
        st.warning("Load sample equipment from the Dashboard first.")

    else:

        machine = st.selectbox("Select equipment", equipment_df["name"])

        @st.fragment(run_every=2)
        def live_panel():
            temp = random.uniform(55, 110)
            pressure = random.uniform(2, 9)
            vibration = random.uniform(0.5, 8)
            rpm = random.uniform(900, 1800)

            g1, g2, g3, g4 = st.columns(4)

            g1.plotly_chart(
                gauge("Temperature", temp, 130, " °C", 85, 100),
                width="stretch", key="g1"
            )
            g2.plotly_chart(
                gauge("Pressure", pressure, 12, " bar", 7, 9),
                width="stretch", key="g2"
            )
            g3.plotly_chart(
                gauge("Vibration", vibration, 10, " mm/s", 4.5, 7),
                width="stretch", key="g3"
            )
            g4.plotly_chart(
                gauge("Speed", rpm, 2200, " RPM", 1700, 2000),
                width="stretch", key="g4"
            )

            if temp > 100 or vibration > 7:
                st.error(f"🚨 {machine}: critical reading! Stop and inspect.")
            elif temp > 85 or vibration > 4.5:
                st.warning(f"⚠️ {machine}: readings are elevated.")
            else:
                st.success(f"✅ {machine}: all readings normal.")

        live_panel()

# ==========================================
# 9. ENGINEERING TOOLS
# ==========================================

elif page == "Engineering Tools":

    st.header("🧮 Maintenance Engineering Calculators")

    t1, t2 = st.tabs(["MTBF / Availability", "Maintenance Cost"])

    with t1:
        hours = st.number_input("Total operating hours", min_value=1.0, value=1000.0)
        fails = st.number_input("Number of failures", min_value=1, value=4)
        repair = st.number_input("Average repair time (hours)", min_value=0.1, value=6.0)

        mtbf = hours / fails
        availability = mtbf / (mtbf + repair)

        a, b = st.columns(2)
        a.metric("MTBF", f"{mtbf:.1f} h")
        b.metric("Availability", f"{availability:.1%}")

    with t2:
        labor = st.number_input("Labor hours", min_value=0.0, value=4.0)
        rate = st.number_input("Labor rate (₱/hr)", min_value=0.0, value=250.0)
        parts = st.number_input("Parts cost (₱)", min_value=0.0, value=1500.0)

        st.metric("Total Cost", format_currency(labor * rate + parts))

# ==========================================
# 10. REPORTS AND CSV EXPORT
# ==========================================

elif page == "Reports & Export":

    st.header("Reports and Data Export")

    equipment_df = get_equipment()
    maintenance_df = get_maintenance()

    st.subheader("Equipment Records")

    st.metric("Registered Equipment", len(equipment_df))

    if not equipment_df.empty:

        st.dataframe(equipment_df, width="stretch")

        st.download_button(
            label="Download Equipment CSV",
            data=equipment_df.to_csv(index=False).encode("utf-8"),
            file_name="maintenx_equipment.csv",
            mime="text/csv"
        )

    else:
        st.info("No equipment records to export.")

    st.divider()

    st.subheader("Maintenance Records")

    st.metric("Total Maintenance Records", len(maintenance_df))

    if not maintenance_df.empty:

        st.dataframe(maintenance_df, width="stretch")

        st.download_button(
            label="Download Maintenance CSV",
            data=maintenance_df.to_csv(index=False).encode("utf-8"),
            file_name="maintenx_maintenance.csv",
            mime="text/csv"
        )

        st.metric(
            "Total Expenses",
            format_currency(calculate_total_expenses(maintenance_df))
        )

    else:
        st.info("No maintenance records to export.")

# ==========================================
# 11. ABOUT THE TEAM
# ==========================================

elif page == "About the Team":

    st.header("About MaintenX")

    st.subheader("Equipment Maintenance Monitoring and Management System")

    st.write(
        "MaintenX is a web-based application developed "
        "to help users monitor equipment conditions, "
        "manage maintenance schedules, record repair "
        "activities, and track maintenance expenses."
    )

    st.divider()

    st.subheader("Project Information")

    st.write("Course: BES 212 – Computer Fundamentals and Programming")
    st.write("Project: Python and Streamlit Engineering Mini-System")
    st.write("System Name: MaintenX")

    st.subheader("Development Team")

    st.write("Member 1: [Menchy M. Tumboy]")
    st.write("Member 2: [Marv Thomas Shalom B. Cuarenta]")
    st.write("Member 3: [Fric Ivan P. Estoria]")

    st.divider()

    st.caption("MaintenX | Developed using Python and Streamlit")
    
