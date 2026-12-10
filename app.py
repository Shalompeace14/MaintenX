import hashlib
import os
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="MaintenX | Asset Care", page_icon="⚙️", layout="wide")

DB_PATH = Path(os.environ.get("MAINTENX_DB_PATH", Path(__file__).with_name("maintenx.db"))).expanduser()
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
STATUSES = ["Operational", "Needs Repair", "Under Maintenance"]
CATEGORIES = ["Machine", "Mechanical Tool", "Electrical Equipment", "Vehicle", "Other"]
WORK_TYPES = ["Preventive", "Corrective", "Inspection"]
RECORD_STATUSES = ["Completed", "In Progress", "Scheduled"]
PAGES = ["Dashboard", "Equipment", "Maintenance", "Maintenance Advisor", "Engineering Tools", "Reports & Import", "About"]

st.session_state.setdefault("flash", None)
st.session_state.setdefault("last_import_digest", None)

st.markdown("""
<style>
:root{--bg:#0b1020;--panel:#1b2540;--line:#303d5c;--text:#f4f7ff;--muted:#aab7cf;--blue:#6675ff}
/* Animated background */
.stApp {
    background:
        radial-gradient(ellipse at 15% 15%, rgba(52, 83, 150, .28), transparent 38%),
        radial-gradient(ellipse at 85% 75%, rgba(77, 54, 140, .22), transparent 42%),
        #0b1020;
    background-size: 140% 140%;
    animation: mx-live-background 18s ease-in-out infinite alternate;
    color: var(--text);
}

@keyframes mx-live-background {
    from { background-position: 0% 0%; }
    to   { background-position: 100% 100%; }}

[data-testid="stAppViewContainer"],[data-testid="stHeader"]{background:transparent}
.block-container{max-width:1600px;padding-top:1.6rem;padding-bottom:3rem;animation:mx-enter .45s cubic-bezier(.2,.7,.2,1) both}
* Page and section entrance animations */
@keyframes mx-enter {
    from { opacity: 0; transform: translateY(12px); }
    to   { opacity: 1; transform: translateY(0); }
}

.block-container {
    animation: mx-enter .5s cubic-bezier(.2,.7,.2,1) both;
}

/* Animate the content when opening a tab */
[role="tabpanel"],
[data-baseweb="tab-panel"] {
    animation: mx-enter .35s ease-out both;
}

/* Gentle hover feedback for dashboard cards and alerts */
[data-testid="stMetric"],
[data-testid="stAlert"] {
    transition: transform .2s ease, box-shadow .2s ease;
}

[data-testid="stMetric"]:hover,
[data-testid="stAlert"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(0, 0, 0, .18);
}

/* Smooth button and tab interaction */
.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button,
button[data-baseweb="tab"] {
    transition: transform .18s ease, box-shadow .18s ease, background-color .18s ease;
}

.stButton > button:active,
.stDownloadButton > button:active,
[data-testid="stFormSubmitButton"] > button:active,
button[data-baseweb="tab"]:active {
    transform: scale(.98);
}

/* Respect reduced-motion settings */
@media (prefers-reduced-motion: reduce) {
    .block-container,
    [role="tabpanel"],
    [data-baseweb="tab-panel"] {
        animation: none !important;
    }
[data-testid="stSidebar"]{background:#151e35;border-right:1px solid var(--line)}
[data-testid="stSidebar"] *{color:var(--text)}
h1,h2,h3{color:var(--text);letter-spacing:-.025em}
p,[data-testid="stCaptionContainer"]{color:var(--muted)}
[data-testid="stMetric"]{background:linear-gradient(145deg,#202b47,#18223b);border:1px solid var(--line);border-radius:15px;padding:1rem 1.1rem}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button{background:#252f4c;color:#f5f7ff;border:1px solid #394767;border-radius:9px;font-weight:650;transition:transform .16s ease,box-shadow .2s ease}
.stButton>button[kind="primary"],[data-testid="stFormSubmitButton"]>button[kind="primary"]{background:var(--blue);border-color:var(--blue);color:white}
.stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stFormSubmitButton"]>button:hover{transform:translateY(-2px);box-shadow:0 6px 18px rgba(102,117,255,.22)}
.stButton>button:active,.stDownloadButton>button:active,[data-testid="stFormSubmitButton"]>button:active{transform:translateY(1px) scale(.98)}
input,textarea,[data-baseweb="select"]>div{background-color:#18223a!important;color:#f5f7ff!important;border-color:#3a4868!important}
.mx-brand{display:flex;align-items:center;gap:7px;width:100%;min-height:44px;padding:8px 0;font-size:20px;font-weight:800;letter-spacing:1px;color:#fff;white-space:nowrap}
.mx-brand span{color:#8e98ff}
.mx-hero{padding:1.35rem 1.55rem;margin:.25rem 0 1.25rem;border:1px solid #334466;border-radius:16px;background:linear-gradient(110deg,#202c4a,#17213a 75%)}
.mx-hero h2{color:#fff;margin:0 0 .35rem;font-size:1.65rem}.mx-hero p{margin:0;color:#aab8d2}
/* Alert bubbles: no blue outline */
[data-testid="stAlert"] {
    border: 1px solid rgba(170, 183, 207, .22) !important;
    border-radius: 12px;
    transition: transform .2s ease, box-shadow .2s ease;
}

[data-testid="stAlert"]:hover,
[data-testid="stAlert"]:active {
    transform: translateY(-3px);
    box-shadow: 0 8px 20px rgba(0, 0, 0, .22);
}

/* Text gently floats when pointed at or touched */
h1, h2, h3, p, label,
[data-testid="stCaptionContainer"] {
    transition: transform .2s ease, color .2s ease, text-shadow .2s ease;
}

h1:hover, h2:hover, h3:hover, p:hover, label:hover,
[data-testid="stCaptionContainer"]:hover,
h1:active, h2:active, h3:active, p:active, label:active,
[data-testid="stCaptionContainer"]:active {
    transform: translateY(-3px);
    color: #dce5f6;
    text-shadow: 0 4px 14px rgba(0, 0, 0, .25);
}

/* Keep motion subtle for users who request reduced motion */
@media (prefers-reduced-motion: reduce) {
    .stApp { animation: none; }
    [data-testid="stAlert"],
    h1, h2, h3, p, label,
    [data-testid="stCaptionContainer"] {
        transition: none;
    }
}
</style>
""", unsafe_allow_html=True)


def db():
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=30000")
    return con


def initialize():
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("""CREATE TABLE IF NOT EXISTS equipment(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL,
            location TEXT NOT NULL, status TEXT NOT NULL, last_maintenance TEXT NOT NULL,
            next_maintenance TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS maintenance(
            record_id INTEGER PRIMARY KEY AUTOINCREMENT, equipment_id INTEGER NOT NULL,
            maintenance_date TEXT NOT NULL, next_maintenance TEXT NOT NULL, type TEXT NOT NULL,
            description TEXT NOT NULL, cost REAL NOT NULL CHECK(cost>=0), record_status TEXT NOT NULL,
            status_after TEXT NOT NULL, FOREIGN KEY(equipment_id) REFERENCES equipment(id) ON DELETE CASCADE)""")


def equipment():
    with db() as c:
        return pd.read_sql_query("SELECT * FROM equipment ORDER BY id", c)


def maintenance():
    with db() as c:
        return pd.read_sql_query("""SELECT m.record_id,m.equipment_id,e.name AS equipment,
            m.maintenance_date,m.next_maintenance,m.type,m.description,m.cost,m.record_status,m.status_after
            FROM maintenance m JOIN equipment e ON e.id=m.equipment_id
            ORDER BY m.maintenance_date DESC,m.record_id DESC""", c)


def sync_schedule(eid):
    with db() as c:
        row = c.execute("""SELECT maintenance_date,next_maintenance,status_after FROM maintenance
            WHERE equipment_id=? AND record_status='Completed'
            ORDER BY maintenance_date DESC,record_id DESC LIMIT 1""", (eid,)).fetchone()
        if row:
            c.execute("UPDATE equipment SET last_maintenance=?,next_maintenance=?,status=? WHERE id=?",
                      (row[0], row[1], row[2], eid))


def flash(message):
    st.session_state["flash"] = message


def money(value):
    return f"₱{float(value):,.2f}"


def import_equipment_csv(upload):
    required = {"name", "category", "location", "status", "last_maintenance", "next_maintenance"}
    try:
        frame = pd.read_csv(upload, dtype=str, keep_default_na=False)
    except (pd.errors.ParserError, UnicodeDecodeError, ValueError) as exc:
        return False, f"Could not read the CSV: {exc}"

    missing = required - set(frame.columns)
    if missing:
        return False, "CSV is missing required columns: " + ", ".join(sorted(missing))
    if frame.empty:
        return False, "The CSV has no equipment rows."
    if len(frame) > 5000:
        return False, "Import is limited to 5,000 equipment rows at a time."

    cleaned = []
    errors = []
    for index, row in frame.iterrows():
        line = index + 2
        name = row["name"].strip()
        category = row["category"].strip()
        location = row["location"].strip()
        status = row["status"].strip()
        if not name or not location:
            errors.append(f"Row {line}: name and location are required.")
            continue
        if len(name) > 200 or len(location) > 200:
            errors.append(f"Row {line}: name and location must be 200 characters or fewer.")
            continue
        if category not in CATEGORIES or status not in STATUSES:
            errors.append(f"Row {line}: category or status is not a supported value.")
            continue
        last = pd.to_datetime(row["last_maintenance"], errors="coerce")
        nxt = pd.to_datetime(row["next_maintenance"], errors="coerce")
        if pd.isna(last) or pd.isna(nxt):
            errors.append(f"Row {line}: maintenance dates must be valid dates (YYYY-MM-DD recommended).")
            continue
        last_date, next_date = last.date(), nxt.date()
        if next_date < last_date:
            errors.append(f"Row {line}: next maintenance date precedes last maintenance date.")
            continue
        cleaned.append((name, category, location, status, last_date.isoformat(), next_date.isoformat()))

    if errors:
        return False, "Import not applied. " + " ".join(errors[:10]) + (" More errors omitted." if len(errors) > 10 else "")

    digest = hashlib.sha256(upload.getvalue()).hexdigest()
    if digest == st.session_state.get("last_import_digest"):
        return False, "This exact CSV has already been imported in this session."
    with db() as c:
        c.executemany("""INSERT INTO equipment(name,category,location,status,last_maintenance,next_maintenance)
            VALUES(?,?,?,?,?,?)""", cleaned)
    st.session_state["last_import_digest"] = digest
    return True, f"Imported {len(cleaned)} equipment record(s). Existing records were not changed."


initialize()

with st.sidebar:
    st.markdown('<div class="mx-brand">⚙️ MAINTEN<span>X</span></div>', unsafe_allow_html=True)
    st.caption("EQUIPMENT CARE · RELIABILITY")
    st.divider()
    page = st.radio("Workspace", PAGES, label_visibility="collapsed")
    st.divider()
    st.caption(f"TODAY · {date.today():%b %d, %Y}")
    st.caption(f"DATABASE · {DB_PATH}")
    if os.environ.get("MAINTENX_DB_PATH"):
        st.success("Custom database path configured.")
    else:
        st.warning("Default local path; configure MAINTENX_DB_PATH for persistent cloud storage.")

st.title(page)
if st.session_state.get("flash"):
    st.success(st.session_state.pop("flash"))

if page == "Dashboard":
    assets, records = equipment(), maintenance()
    today = date.today()
    today_text = today.isoformat()
    st.markdown(f'<div class="mx-hero"><h2>Maintenance Overview</h2><p>Asset health and maintenance activity at a glance · {today:%A, %B %d, %Y}</p></div>', unsafe_allow_html=True)

    if assets.empty:
        st.info("Your maintenance workspace is ready. Register equipment to start tracking asset health.")
        if st.button("Load sample workspace", type="primary"):
            samples = [("CNC Lathe Machine","Machine","Machine Shop A","Operational",20,10),("Hydraulic Press 50T","Machine","Fabrication Bay","Needs Repair",45,-3),("Air Compressor","Machine","Utility Room","Operational",10,20),("Diesel Generator 100kVA","Electrical Equipment","Power House","Under Maintenance",30,2),("Centrifugal Pump P-101","Machine","Pump Station","Operational",15,15),("Forklift FL-02","Vehicle","Warehouse","Operational",60,-5)]
            with db() as c:
                c.executemany("INSERT INTO equipment(name,category,location,status,last_maintenance,next_maintenance) VALUES(?,?,?,?,?,?)",[(n,cat,loc,s,(today-timedelta(days=last)).isoformat(),(today+timedelta(days=due)).isoformat()) for n,cat,loc,s,last,due in samples])
            flash("Sample equipment added.")
            st.rerun()
    else:
        overdue = assets[assets.next_maintenance < today_text].copy()
        due = assets[assets.next_maintenance == today_text].copy()
        week = assets[(assets.next_maintenance > today_text) & (assets.next_maintenance <= (today+timedelta(days=7)).isoformat())].copy()
        spend = records.cost.sum() if not records.empty else 0

        cols = st.columns(5)
        cols[0].metric("TOTAL ASSETS", len(assets))
        cols[1].metric("OPERATIONAL", int((assets.status == "Operational").sum()))
        cols[2].metric("NEEDS REPAIR", int((assets.status == "Needs Repair").sum()))
        cols[3].metric("OVERDUE", len(overdue), "Action required" if len(overdue) else "All clear", delta_color="inverse")
        cols[4].metric("MAINTENANCE SPEND", money(spend))

        st.subheader("Maintenance alerts")
        if not overdue.empty:
            view = overdue[["id","name","location","status","next_maintenance"]].copy()
            view["Days overdue"] = (today-pd.to_datetime(view.next_maintenance).dt.date).apply(lambda x: x.days)
            st.error(f"{len(overdue)} asset(s) need attention — maintenance due date has passed.")
            st.dataframe(view.sort_values("Days overdue", ascending=False), hide_index=True, use_container_width=True)
        elif not due.empty:
            st.warning(f"{len(due)} asset(s) are due for maintenance today.")
            st.dataframe(due[["id","name","location","status","next_maintenance"]], hide_index=True, use_container_width=True)
        else:
            st.success("No overdue maintenance. Equipment schedules are up to date.")

        if not week.empty:
            st.info(f"{len(week)} more asset(s) are due within 7 days.")
            st.dataframe(week[["id","name","location","status","next_maintenance"]], hide_index=True, use_container_width=True)

        left, right = st.columns([1,1.5])
        with left:
            st.subheader("Equipment health")
            health = assets.status.value_counts().rename_axis("Status").reset_index(name="Assets")
            fig = px.pie(health, names="Status", values="Assets", hole=.6, color="Status",color_discrete_map={"Operational":"#35c98d","Needs Repair":"#f15b72","Under Maintenance":"#f5ae45"})
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color="#dce5f6",legend_title_text="")
            st.plotly_chart(fig, use_container_width=True)
        with right:
            st.subheader("Maintenance cost by asset")
            if records.empty:
                st.info("Log maintenance work to see cost performance.")
            else:
                costs = records.groupby("equipment", as_index=False).cost.sum().sort_values("cost")
                fig = px.bar(costs, x="cost", y="equipment", orientation="h", labels={"cost":"Cost (₱)","equipment":"Asset"},color_discrete_sequence=["#6675ff"])
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color="#dce5f6")
                st.plotly_chart(fig, use_container_width=True)

        st.subheader("Recent maintenance activity")
        st.dataframe(records.head(8), hide_index=True, use_container_width=True) if not records.empty else st.caption("No work orders have been recorded yet.")

elif page == "Equipment":
    st.caption("Equipment register · Add assets, update their details, or remove records.")
    add, edit, delete, listing = st.tabs(["＋ Add asset","✎ Edit asset","⌫ Delete asset","Asset register"])
    with add:
        with st.form("add_asset"):
            name = st.text_input("Equipment name", max_chars=200)
            category = st.selectbox("Category", CATEGORIES)
            location = st.text_input("Location", max_chars=200)
            status = st.selectbox("Status", STATUSES)
            last = st.date_input("Last maintenance", date.today())
            nxt = st.date_input("Next maintenance", date.today()+timedelta(days=30))
            save = st.form_submit_button("Register asset", type="primary")
        if save:
            if not name.strip() or not location.strip():
                st.error("Name and location are required.")
            elif nxt < last:
                st.error("Next maintenance must not precede the last maintenance date.")
            else:
                with db() as c:
                    c.execute("INSERT INTO equipment(name,category,location,status,last_maintenance,next_maintenance) VALUES(?,?,?,?,?,?)",(name.strip(),category,location.strip(),status,last.isoformat(),nxt.isoformat()))
                flash("Equipment registered.")
                st.rerun()
    with edit:
        df = equipment()
        if df.empty:
            st.info("No equipment available to edit.")
        else:
            eid = st.selectbox("Select asset", df.id.tolist(), format_func=lambda x: f"{x} · {df.loc[df.id==x,'name'].iloc[0]}", key="edit_asset_id")
            row = df[df.id == eid].iloc[0]
            with st.form(f"edit_asset_{eid}"):
                n = st.text_input("Equipment name", row.name, max_chars=200)
                cat = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(row.category) if row.category in CATEGORIES else 0)
                loc = st.text_input("Location", row.location, max_chars=200)
                stat = st.selectbox("Status", STATUSES, index=STATUSES.index(row.status) if row.status in STATUSES else 0)
                last = st.date_input("Last maintenance", date.fromisoformat(row.last_maintenance))
                nxt = st.date_input("Next maintenance", date.fromisoformat(row.next_maintenance))
                save = st.form_submit_button("Save changes", type="primary")
            if save:
                if not n.strip() or not loc.strip():
                    st.error("Name and location are required.")
                elif nxt < last:
                    st.error("Next maintenance must not precede the last maintenance date.")
                else:
                    with db() as c:
                        c.execute("UPDATE equipment SET name=?,category=?,location=?,status=?,last_maintenance=?,next_maintenance=? WHERE id=?",(n.strip(),cat,loc.strip(),stat,last.isoformat(),nxt.isoformat(),eid))
                    flash("Equipment updated.")
                    st.rerun()
    with delete:
        df = equipment()
        if df.empty:
            st.info("No equipment available to delete.")
        else:
            eid = st.selectbox("Select asset", df.id.tolist(), format_func=lambda x: f"{x} · {df.loc[df.id==x,'name'].iloc[0]}", key="delete_asset_id")
            st.warning("Deleting an asset also permanently deletes its maintenance history.")
            if st.button("Delete selected asset"):
                with db() as c:
                    c.execute("DELETE FROM equipment WHERE id=?", (eid,))
                flash("Asset and related records deleted.")
                st.rerun()
    with listing:
        df = equipment()
        if df.empty:
            st.info("No equipment registered.")
        else:
            q = st.text_input("Search equipment")
            status_filter = st.multiselect("Filter by status", STATUSES, default=STATUSES)
            view = df[df.status.isin(status_filter)]
            if q.strip():
                view = view[view.name.str.contains(q.strip(), case=False, regex=False) | view.id.astype(str).str.contains(q.strip(), regex=False)]
            st.dataframe(view, hide_index=True, use_container_width=True)

elif page == "Maintenance":
    st.caption("Work order history · Correct records and keep schedules current.")
    assets, records = equipment(), maintenance()
    if assets.empty:
        st.warning("Register equipment before logging maintenance.")
    else:
        add, edit, delete, history = st.tabs(["＋ Log work","✎ Edit work order","⌫ Delete work order","History"])
        ids = assets.id.tolist()
        label = lambda x: f"{x} · {assets.loc[assets.id==x,'name'].iloc[0]}"

        with add:
            with st.form("add_work"):
                eid = st.selectbox("Equipment", ids, format_func=label)
                work = st.date_input("Maintenance date", date.today())
                nxt = st.date_input("Next maintenance", date.today()+timedelta(days=30))
                kind = st.selectbox("Work type", WORK_TYPES)
                desc = st.text_area("Work description", max_chars=2000)
                cost = st.number_input("Cost (₱)", min_value=0.0, value=0.0, step=100.0)
                rstatus = st.selectbox("Record status", RECORD_STATUSES)
                after = st.selectbox("Equipment condition after work", STATUSES)
                save = st.form_submit_button("Save work order", type="primary")
            if save:
                if not desc.strip():
                    st.error("Description is required.")
                elif nxt < work:
                    st.error("Next maintenance cannot precede the work date.")
                else:
                    with db() as c:
                        c.execute("INSERT INTO maintenance(equipment_id,maintenance_date,next_maintenance,type,description,cost,record_status,status_after) VALUES(?,?,?,?,?,?,?,?)",(eid,work.isoformat(),nxt.isoformat(),kind,desc.strip(),cost,rstatus,after))
                    if rstatus == "Completed":
                        sync_schedule(eid)
                    flash("Work order saved.")
                    st.rerun()

        with edit:
            if maintenance().empty:
                st.info("No maintenance records to edit.")
            else:
                records = maintenance()
                rid = st.selectbox("Select work order", records.record_id.tolist(), format_func=lambda x: f"#{x} · {records.loc[records.record_id==x,'equipment'].iloc[0]}", key="edit_work_id")
                row = records[records.record_id == rid].iloc[0]
                old = int(row.equipment_id)
                with st.form(f"edit_work_{rid}"):
                    eid = st.selectbox("Equipment", ids, index=ids.index(old), format_func=label)
                    work = st.date_input("Maintenance date", date.fromisoformat(row.maintenance_date))
                    nxt = st.date_input("Next maintenance", date.fromisoformat(row.next_maintenance))
                    kind = st.selectbox("Work type", WORK_TYPES, index=WORK_TYPES.index(row.type) if row.type in WORK_TYPES else 0)
                    desc = st.text_area("Work description", row.description, max_chars=2000)
                    cost = st.number_input("Cost (₱)", min_value=0.0, value=max(0.0,float(row.cost)), step=100.0)
                    rstatus = st.selectbox("Record status", RECORD_STATUSES, index=RECORD_STATUSES.index(row.record_status) if row.record_status in RECORD_STATUSES else 0)
                    after = st.selectbox("Equipment condition after work", STATUSES, index=STATUSES.index(row.status_after) if row.status_after in STATUSES else 0)
                    save = st.form_submit_button("Save work order changes", type="primary")
                if save:
                    if not desc.strip():
                        st.error("Description is required.")
                    elif nxt < work:
                        st.error("Next maintenance cannot precede the work date.")
                    else:
                        with db() as c:
                            c.execute("UPDATE maintenance SET equipment_id=?,maintenance_date=?,next_maintenance=?,type=?,description=?,cost=?,record_status=?,status_after=? WHERE record_id=?",(eid,work.isoformat(),nxt.isoformat(),kind,desc.strip(),cost,rstatus,after,rid))
                        sync_schedule(old)
                        if eid != old:
                            sync_schedule(eid)
                        flash("Work order updated.")
                        st.rerun()

        with delete:
            records = maintenance()
            if records.empty:
                st.info("No maintenance records to delete.")
            else:
                rid = st.selectbox("Select work order", records.record_id.tolist(), format_func=lambda x: f"#{x} · {records.loc[records.record_id==x,'equipment'].iloc[0]}", key="delete_work_id")
                eid = int(records.loc[records.record_id == rid, "equipment_id"].iloc[0])
                st.warning("This permanently removes the selected work order.")
                if st.button("Delete work order"):
                    with db() as c:
                        c.execute("DELETE FROM maintenance WHERE record_id=?", (rid,))
                    sync_schedule(eid)
                    flash("Work order deleted.")
                    st.rerun()

        with history:
            records = maintenance()
            if records.empty:
                st.info("No maintenance records logged.")
            else:
                st.dataframe(records, hide_index=True, use_container_width=True)
                st.metric("Total recorded cost", money(records.cost.sum()))

elif page == "Maintenance Advisor":
    st.caption("Practical recommendations based on registered assets and maintenance history.")
    assets, records = equipment(), maintenance()

    if assets.empty:
        st.info("Register equipment and log maintenance work to receive advice.")
    else:
        today = date.today()
        overdue = assets[assets.next_maintenance < today.isoformat()].copy()
        due_soon = assets[(assets.next_maintenance >= today.isoformat()) & (assets.next_maintenance <= (today+timedelta(days=7)).isoformat())].copy()
        repair = assets[assets.status == "Needs Repair"].copy()

        st.subheader("Workspace priorities")
        if not overdue.empty:
            st.error("High priority: schedule immediate maintenance for overdue assets.")
            st.dataframe(overdue[["id","name","location","next_maintenance","status"]], hide_index=True, use_container_width=True)
        if not repair.empty:
            st.warning("Inspect assets marked Needs Repair before further operation.")
            st.dataframe(repair[["id","name","location","next_maintenance"]], hide_index=True, use_container_width=True)
        if not due_soon.empty:
            st.info("Plan work for assets due within the next 7 days.")
            st.dataframe(due_soon[["id","name","location","next_maintenance"]], hide_index=True, use_container_width=True)
        if overdue.empty and repair.empty and due_soon.empty:
            st.success("No urgent schedule or repair alert was found.")

        st.divider()
        st.subheader("Asset-specific recommendation")
        eid = st.selectbox("Choose an asset", assets.id.tolist(), format_func=lambda x: f"{x} · {assets.loc[assets.id==x,'name'].iloc[0]}")
        asset = assets[assets.id == eid].iloc[0]
        asset_records = records[records.equipment_id == eid].copy() if not records.empty else pd.DataFrame()

        next_date = date.fromisoformat(asset.next_maintenance)
        days_until = (next_date-today).days

        if asset.status == "Needs Repair":
            st.error("**Priority: Repair and inspection**")
            st.write("Keep the asset out of normal use until it is inspected. Review the issue, replace worn or damaged parts, test it safely, and update the equipment status after approval.")
        elif asset.status == "Under Maintenance":
            st.warning("**Priority: Maintenance in progress**")
            st.write("Complete the work order, document the parts and labor used, test the asset, and update it to Operational only after a successful inspection.")
        elif days_until < 0:
            st.error(f"**Priority: Overdue by {-days_until} day(s)**")
            st.write("Arrange maintenance as soon as possible. If the asset is critical or currently unsafe, use a temporary operating restriction and escalate to the maintenance supervisor.")
        elif days_until <= 7:
            st.warning(f"**Due within {days_until} day(s)**")
            st.write("Prepare the work order now, check required parts and manpower, and schedule service during an appropriate downtime window.")
        else:
            st.success("**No immediate maintenance alert**")
            st.write("Continue routine inspection and document any unusual noise, heat, vibration, fluid leak, or performance loss.")

        if not asset_records.empty:
            recent = asset_records.sort_values("maintenance_date", ascending=False).head(5)
            st.subheader("Recent maintenance history")
            st.dataframe(recent[["maintenance_date","type","description","cost","record_status","status_after"]], hide_index=True, use_container_width=True)
            repeated_types = recent["type"].value_counts()
            if repeated_types.iloc[0] >= 2:
                st.info(f"Repeated work type detected: **{repeated_types.index[0]}**. Consider checking the root cause and whether a preventive maintenance interval should be adjusted.")

        st.caption("Advice is rule-based and uses stored data only. Always follow the manufacturer manual and applicable safety procedures.")

elif page == "Engineering Tools":
    st.caption("Planning calculators for reliability and maintenance costs.")
    a,b = st.tabs(["MTBF & Availability","Cost Estimate"])
    with a:
        x,y,z = st.columns(3)
        hours = x.number_input("Operating hours", min_value=0.0, value=1000.0)
        failures = y.number_input("Failures", min_value=0, value=4)
        repair = z.number_input("Average repair time (hours)", min_value=0.0, value=6.0)
        if failures == 0:
            st.warning("Enter at least one failure to calculate MTBF.")
        else:
            mtbf = hours/failures
            availability = mtbf/(mtbf+repair) if mtbf+repair > 0 else 0.0
            c1,c2 = st.columns(2)
            c1.metric("MEAN TIME BETWEEN FAILURES", f"{mtbf:,.1f} hours")
            c2.metric("ESTIMATED AVAILABILITY", f"{availability:.1%}")
    with b:
        x,y,z = st.columns(3)
        labor = x.number_input("Labor hours", min_value=0.0, value=4.0)
        rate = y.number_input("Labor rate (₱/hour)", min_value=0.0, value=250.0)
        parts = z.number_input("Parts cost (₱)", min_value=0.0, value=1500.0)
        st.metric("ESTIMATED MAINTENANCE COST", money(labor*rate+parts))

elif page == "Reports & Import":
    assets, records = equipment(), maintenance()
    st.caption("Review maintenance records, import equipment CSV files, and download portable backups.")
    a,b,c = st.columns(3)
    a.metric("EQUIPMENT",len(assets))
    b.metric("WORK ORDERS",len(records))
    c.metric("TOTAL SPEND",money(records.cost.sum() if not records.empty else 0))

    import_tab,equipment_tab,maintenance_tab = st.tabs(["Import equipment CSV","Equipment CSV","Maintenance CSV"])
    with import_tab:
        st.write("Upload an equipment CSV containing name, category, location, status, last_maintenance, and next_maintenance.")
        upload = st.file_uploader("Choose equipment CSV", type=["csv"], key="equipment_csv_upload")
        if upload is not None and st.button("Import equipment records", type="primary"):
            ok,message = import_equipment_csv(upload)
            (st.success if ok else st.error)(message)
            if ok:
                st.rerun()
    with equipment_tab:
        if assets.empty:
            st.info("No equipment to export.")
        else:
            st.dataframe(assets, hide_index=True, use_container_width=True)
            st.download_button("Download equipment CSV", assets.to_csv(index=False).encode("utf-8"), "maintenx_equipment.csv", "text/csv")
    with maintenance_tab:
        if records.empty:
            st.info("No maintenance records to export.")
        else:
            st.dataframe(records, hide_index=True, use_container_width=True)
            st.download_button("Download maintenance CSV", records.to_csv(index=False).encode("utf-8"), "maintenx_maintenance.csv", "text/csv")

else:
    st.subheader("Equipment Maintenance Monitoring and Management System")
    st.write("MaintenX helps teams maintain an equipment register, plan service dates, record completed work, identify overdue assets, and review maintenance costs.")
    st.markdown("**Course:** BES 212 – Computer Fundamentals and Programming · **Storage:** SQLite")
    st.caption("Local database file: maintenx.db. For cloud deployment, set MAINTENX_DB_PATH to a path inside a persistent mounted volume.")
    st.markdown("**Development team**")
    st.write("Menchy M. Tumboy · Marv Thomas Shalom B. Cuarenta · Friz Ivan P. Estoria")
