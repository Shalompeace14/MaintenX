import io
import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# ============================================================
# MaintenX | Equipment Maintenance Monitoring System
# ============================================================

st.set_page_config(
    page_title="MaintenX | Asset Care",
    page_icon="⚙️",
    layout="wide",
)

# SQLite database path. Locally, this creates maintenx.db beside app.py.
# For Streamlit Community Cloud, see the storage note below.
DB_PATH = Path(__file__).with_name("maintenx.db")

EQUIPMENT_STATUSES = [
    "Operational",
    "Needs Repair",
    "Under Maintenance",
]
CATEGORIES = [
    "Machine",
    "Mechanical Tool",
    "Electrical Equipment",
    "Vehicle",
    "Other",
]
MAINTENANCE_TYPES = ["Preventive", "Corrective", "Inspection"]
RECORD_STATUSES = ["Completed", "In Progress", "Scheduled"]

ICONS = {
    "Machine": "⚙️",
    "Mechanical Tool": "🔧",
    "Electrical Equipment": "⚡",
    "Vehicle": "🚜",
    "Other": "◇",
}

NAVIGATION = [
    "Dashboard",
    "Equipment",
    "Maintenance",
    "Live Monitoring",
    "Engineering Tools",
    "Reports & Import",
    "About",
]


# ============================================================
# Visual styling
# ============================================================

st.markdown(
    """
    <style>
    :root {
        --ink: #1c2b3a;
        --muted: #64748b;
        --blue: #2563a6;
        --blue-dark: #174675;
        --line: #cbd5e1;
        --canvas: #e8edf3;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 8% 0%, #d7e5f3 0, transparent 38%),
            var(--canvas);
        color: var(--ink);
    }

    [data-testid="stAppViewContainer"] { background: transparent; }
    [data-testid="stHeader"] { background: rgba(232, 237, 243, .88); }
    .block-container { max-width: 1500px; padding-top: 1.5rem; }
    h1, h2, h3 { color: var(--ink); letter-spacing: -.025em; }

    [data-testid="stMetric"] {
        border: 1px solid var(--line);
        border-top: 3px solid var(--blue);
        border-radius: 14px;
        padding: 1rem;
        background: rgba(255,255,255,.88);
        transition: transform .18s ease, box-shadow .18s ease;
    }
    [data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 24px #173a5020;
    }

    @keyframes button-press {
        0% { transform: scale(1); }
        55% { transform: scale(.95); }
        100% { transform: scale(1); }
    }

    .stButton > button,
    .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] > button {
        border-radius: 10px;
        font-weight: 650;
        transition: transform .16s ease, box-shadow .16s ease;
    }
    .stButton > button:hover,
    .stDownloadButton > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 7px 17px #173a5020;
    }
    .stButton > button:active,
    .stDownloadButton > button:active,
    [data-testid="stFormSubmitButton"] > button:active {
        animation: button-press .22s ease-out;
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: .01ms !important;
            transition-duration: .01ms !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# Database setup and shared functions
# ============================================================

def get_connection():
    """Open a SQLite connection and enable foreign-key checks."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    """Create the tables if they do not exist yet."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS equipment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                location TEXT NOT NULL,
                status TEXT NOT NULL,
                last_maintenance TEXT NOT NULL,
                next_maintenance TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS maintenance (
                record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                equipment_id INTEGER NOT NULL,
                maintenance_date TEXT NOT NULL,
                next_maintenance TEXT NOT NULL,
                type TEXT NOT NULL,
                description TEXT NOT NULL,
                cost REAL NOT NULL CHECK(cost >= 0),
                record_status TEXT NOT NULL,
                status_after TEXT NOT NULL,
                FOREIGN KEY(equipment_id) REFERENCES equipment(id)
                    ON DELETE CASCADE
            )
            """
        )


def get_equipment():
    with get_connection() as connection:
        return pd.read_sql_query(
            "SELECT * FROM equipment ORDER BY id",
            connection,
        )


def get_maintenance():
    with get_connection() as connection:
        return pd.read_sql_query(
            """
            SELECT m.record_id, m.equipment_id, e.name AS equipment,
                   m.maintenance_date, m.next_maintenance, m.type,
                   m.description, m.cost, m.record_status, m.status_after
            FROM maintenance AS m
            JOIN equipment AS e ON e.id = m.equipment_id
            ORDER BY m.maintenance_date DESC, m.record_id DESC
            """,
            connection,
        )


def set_flash(message, kind="success"):
    st.session_state["flash"] = {"message": message, "kind": kind}


def show_flash():
    flash = st.session_state.pop("flash", None)
    if not flash:
        return

    if flash["kind"] == "error":
        st.error(flash["message"])
    elif flash["kind"] == "warning":
        st.warning(flash["message"])
    else:
        st.success(flash["message"])


def is_valid_date(value):
    """Return True if value is a valid ISO date in YYYY-MM-DD format."""
    try:
        date.fromisoformat(str(value))
        return True
    except (TypeError, ValueError):
        return False


def currency(amount):
    return f"₱{float(amount):,.2f}"


def update_equipment_schedule(equipment_id, last_date, next_date, status):
    """Apply a completed maintenance record's dates and condition to its asset."""
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE equipment
            SET last_maintenance = ?, next_maintenance = ?, status = ?
            WHERE id = ?
            """,
            (last_date, next_date, status, equipment_id),
        )


def add_equipment(name, category, location, status, last_date, next_date):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO equipment
                (name, category, location, status, last_maintenance, next_maintenance)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, category, location, status, last_date, next_date),
        )


def update_equipment(equipment_id, name, category, location, status, last_date, next_date):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE equipment
            SET name = ?, category = ?, location = ?, status = ?,
                last_maintenance = ?, next_maintenance = ?
            WHERE id = ?
            """,
            (name, category, location, status, last_date, next_date, equipment_id),
        )


def delete_equipment(equipment_id):
    """Delete an asset and its related maintenance records."""
    with get_connection() as connection:
        connection.execute("DELETE FROM equipment WHERE id = ?", (equipment_id,))


def add_maintenance(
    equipment_id,
    maintenance_date,
    next_date,
    work_type,
    description,
    cost,
    record_status,
    status_after,
):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO maintenance
                (equipment_id, maintenance_date, next_maintenance, type,
                 description, cost, record_status, status_after)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                equipment_id,
                maintenance_date,
                next_date,
                work_type,
                description,
                cost,
                record_status,
                status_after,
            ),
        )

    # Only completed work changes the equipment's current maintenance details.
    if record_status == "Completed":
        update_equipment_schedule(
            equipment_id, maintenance_date, next_date, status_after
        )


def update_maintenance(
    record_id,
    equipment_id,
    maintenance_date,
    next_date,
    work_type,
    description,
    cost,
    record_status,
    status_after,
):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE maintenance
            SET equipment_id = ?, maintenance_date = ?, next_maintenance = ?,
                type = ?, description = ?, cost = ?, record_status = ?,
                status_after = ?
            WHERE record_id = ?
            """,
            (
                equipment_id,
                maintenance_date,
                next_date,
                work_type,
                description,
                cost,
                record_status,
                status_after,
                record_id,
            ),
        )

    if record_status == "Completed":
        update_equipment_schedule(
            equipment_id, maintenance_date, next_date, status_after
        )


def delete_maintenance(record_id):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM maintenance WHERE record_id = ?",
            (record_id,),
        )


def load_sample_data():
    """Add sample data only when the equipment table is empty."""
    if not get_equipment().empty:
        return False

    today = date.today()
    samples = [
        ("CNC Lathe Machine", "Machine", "Machine Shop A", "Operational", 20, 10),
        ("Hydraulic Press 50T", "Machine", "Fabrication Bay", "Needs Repair", 45, -3),
        ("Air Compressor", "Machine", "Utility Room", "Operational", 10, 20),
        ("Diesel Generator 100kVA", "Electrical Equipment", "Power House", "Under Maintenance", 30, 2),
        ("Centrifugal Pump P-101", "Machine", "Pump Station", "Operational", 15, 15),
        ("Forklift FL-02", "Vehicle", "Warehouse", "Operational", 60, -5),
        ("Torque Wrench Set", "Mechanical Tool", "Tool Crib", "Operational", 5, 25),
        ("Belt Conveyor Motor", "Electrical Equipment", "Assembly Line", "Needs Repair", 40, 0),
    ]

    with get_connection() as connection:
        ids = []
        for name, category, location, status, last_age, next_days in samples:
            cursor = connection.execute(
                """
                INSERT INTO equipment
                    (name, category, location, status, last_maintenance, next_maintenance)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    category,
                    location,
                    status,
                    (today - timedelta(days=last_age)).isoformat(),
                    (today + timedelta(days=next_days)).isoformat(),
                ),
            )
            ids.append(cursor.lastrowid)

        sample_records = [
            (ids[0], 20, "Preventive", "Spindle lubrication, belt check", 3500.0),
            (ids[1], 45, "Corrective", "Hydraulic seal replacement", 12500.0),
            (ids[3], 30, "Inspection", "Fuel filter and coolant inspection", 2200.0),
            (ids[4], 15, "Preventive", "Bearing greasing, alignment check", 1800.0),
            (ids[5], 60, "Corrective", "Brake pad replacement", 6400.0),
        ]
        for equipment_id, age, work_type, description, cost in sample_records:
            work_date = today - timedelta(days=age)
            connection.execute(
                """
                INSERT INTO maintenance
                    (equipment_id, maintenance_date, next_maintenance, type,
                     description, cost, record_status, status_after)
                VALUES (?, ?, ?, ?, ?, ?, 'Completed', 'Operational')
                """,
                (
                    equipment_id,
                    work_date.isoformat(),
                    (today + timedelta(days=30)).isoformat(),
                    work_type,
                    description,
                    cost,
                ),
            )
    return True


def validate_equipment_row(row):
    required = [
        "name",
        "category",
        "location",
        "status",
        "last_maintenance",
        "next_maintenance",
    ]
    for column in required:
        if pd.isna(row.get(column)) or not str(row.get(column)).strip():
            raise ValueError(f"Equipment CSV has a blank value in '{column}'.")

    if str(row["category"]) not in CATEGORIES:
        raise ValueError(f"Unknown equipment category: {row['category']}")
    if str(row["status"]) not in EQUIPMENT_STATUSES:
        raise ValueError(f"Unknown equipment status: {row['status']}")
    if not is_valid_date(row["last_maintenance"]):
        raise ValueError("Invalid last_maintenance date. Use YYYY-MM-DD.")
    if not is_valid_date(row["next_maintenance"]):
        raise ValueError("Invalid next_maintenance date. Use YYYY-MM-DD.")
    if str(row["next_maintenance"]) < str(row["last_maintenance"]):
        raise ValueError("Next maintenance date cannot precede last maintenance.")


def import_equipment_csv(uploaded_file):
    frame = pd.read_csv(uploaded_file)
    required = {
        "name",
        "category",
        "location",
        "status",
        "last_maintenance",
        "next_maintenance",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(
            "Equipment CSV is missing columns: " + ", ".join(sorted(missing))
        )

    with get_connection() as connection:
        for _, row in frame.iterrows():
            validate_equipment_row(row)
            equipment_id = row.get("id")

            if pd.notna(equipment_id):
                equipment_id = int(equipment_id)
                exists = connection.execute(
                    "SELECT id FROM equipment WHERE id = ?",
                    (equipment_id,),
                ).fetchone()
                if exists:
                    raise ValueError(
                        f"Equipment ID {equipment_id} already exists. "
                        "Remove duplicate IDs or import into an empty database."
                    )
                connection.execute(
                    """
                    INSERT INTO equipment
                        (id, name, category, location, status,
                         last_maintenance, next_maintenance)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        equipment_id,
                        str(row["name"]).strip(),
                        str(row["category"]),
                        str(row["location"]).strip(),
                        str(row["status"]),
                        str(row["last_maintenance"]),
                        str(row["next_maintenance"]),
                    ),
                )
            else:
                connection.execute(
                    """
                    INSERT INTO equipment
                        (name, category, location, status,
                         last_maintenance, next_maintenance)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(row["name"]).strip(),
                        str(row["category"]),
                        str(row["location"]).strip(),
                        str(row["status"]),
                        str(row["last_maintenance"]),
                        str(row["next_maintenance"]),
                    ),
                )

    return len(frame)


def import_maintenance_csv(uploaded_file):
    frame = pd.read_csv(uploaded_file)
    required = {
        "equipment_id",
        "maintenance_date",
        "next_maintenance",
        "type",
        "description",
        "cost",
        "record_status",
        "status_after",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(
            "Maintenance CSV is missing columns: " + ", ".join(sorted(missing))
        )

    with get_connection() as connection:
        for _, row in frame.iterrows():
            for column in required:
                if pd.isna(row.get(column)) or not str(row.get(column)).strip():
                    raise ValueError(f"Blank value in maintenance column '{column}'.")

            equipment_id = int(row["equipment_id"])
            exists = connection.execute(
                "SELECT id FROM equipment WHERE id = ?",
                (equipment_id,),
            ).fetchone()
            if not exists:
                raise ValueError(
                    f"Maintenance record refers to missing equipment ID {equipment_id}. "
                    "Import equipment first."
                )

            if str(row["type"]) not in MAINTENANCE_TYPES:
                raise ValueError(f"Unknown maintenance type: {row['type']}")
            if str(row["record_status"]) not in RECORD_STATUSES:
                raise ValueError(f"Unknown maintenance status: {row['record_status']}")
            if str(row["status_after"]) not in EQUIPMENT_STATUSES:
                raise ValueError(f"Unknown equipment condition: {row['status_after']}")
            if not is_valid_date(row["maintenance_date"]):
                raise ValueError("Invalid maintenance_date. Use YYYY-MM-DD.")
            if not is_valid_date(row["next_maintenance"]):
                raise ValueError("Invalid next_maintenance. Use YYYY-MM-DD.")

            cost = float(row["cost"])
            if cost < 0:
                raise ValueError("Maintenance cost cannot be negative.")

            record_id = row.get("record_id")
            if pd.notna(record_id):
                record_id = int(record_id)
                duplicate = connection.execute(
                    "SELECT record_id FROM maintenance WHERE record_id = ?",
                    (record_id,),
                ).fetchone()
                if duplicate:
                    raise ValueError(
                        f"Maintenance record ID {record_id} already exists."
                    )
                connection.execute(
                    """
                    INSERT INTO maintenance
                        (record_id, equipment_id, maintenance_date,
                         next_maintenance, type, description, cost,
                         record_status, status_after)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record_id,
                        equipment_id,
                        str(row["maintenance_date"]),
                        str(row["next_maintenance"]),
                        str(row["type"]),
                        str(row["description"]).strip(),
                        cost,
                        str(row["record_status"]),
                        str(row["status_after"]),
                    ),
                )
            else:
                connection.execute(
                    """
                    INSERT INTO maintenance
                        (equipment_id, maintenance_date, next_maintenance,
                         type, description, cost, record_status, status_after)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        equipment_id,
                        str(row["maintenance_date"]),
                        str(row["next_maintenance"]),
                        str(row["type"]),
                        str(row["description"]).strip(),
                        cost,
                        str(row["record_status"]),
                        str(row["status_after"]),
                    ),
                )

    return len(frame)


# Create the database before showing pages.
initialize_database()


# ============================================================
# Sidebar navigation and shared header
# ============================================================

with st.sidebar:
    st.markdown("## ⚙️ MaintenX")
    st.caption("Equipment care and reliability")
    page = st.radio("Navigation", NAVIGATION, label_visibility="collapsed")
    st.divider()
    st.caption(f"Today: {date.today().strftime('%B %d, %Y')}")
    st.caption("Local database: maintenx.db")

st.title(page)
show_flash()


# ============================================================
# Dashboard
# ============================================================

if page == "Dashboard":
    st.caption("A snapshot of equipment health, maintenance schedules, and spending.")

    equipment_df = get_equipment()
    maintenance_df = get_maintenance()
    today = date.today()
    today_text = today.isoformat()

    if equipment_df.empty:
        st.info("There are no assets yet. Add equipment or load sample data.")
        if st.button("Load sample workspace", type="primary"):
            if load_sample_data():
                set_flash("Sample equipment and maintenance history added.")
            else:
                set_flash("The equipment table already contains records.", "warning")
            st.rerun()
    else:
        total_count = len(equipment_df)
        operational_count = int((equipment_df["status"] == "Operational").sum())
        in_maintenance_count = int(
            (equipment_df["status"] == "Under Maintenance").sum()
        )
        overdue_df = equipment_df[
            equipment_df["next_maintenance"] < today_text
        ].copy()

        upcoming_limit = (today + timedelta(days=7)).isoformat()
        upcoming_df = equipment_df[
            (equipment_df["next_maintenance"] >= today_text)
            & (equipment_df["next_maintenance"] <= upcoming_limit)
        ].copy()

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total equipment", total_count)
        m2.metric("Operational", operational_count)
        m3.metric("Under maintenance", in_maintenance_count)
        m4.metric("Overdue maintenance", len(overdue_df))

        st.divider()
        left, right = st.columns(2)

        with left:
            st.subheader("Equipment status")
            status_counts = (
                equipment_df["status"]
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Equipment")
            )
            fig = px.pie(
                status_counts,
                names="Status",
                values="Equipment",
                hole=0.55,
                color_discrete_sequence=["#2563a6", "#42a5a0", "#e0a33a"],
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=10, b=10, l=5, r=5),
                legend_title_text="",
            )
            st.plotly_chart(fig, use_container_width=True)

        with right:
            st.subheader("Maintenance cost by asset")
            if maintenance_df.empty:
                st.info("Add maintenance records to view cost totals.")
            else:
                costs = (
                    maintenance_df.groupby("equipment", as_index=False)["cost"]
                    .sum()
                    .sort_values("cost")
                )
                fig = px.bar(
                    costs,
                    x="cost",
                    y="equipment",
                    orientation="h",
                    labels={"cost": "Cost (₱)", "equipment": "Equipment"},
                    color_discrete_sequence=["#2563a6"],
                )
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    margin=dict(t=10, b=10, l=5, r=5),
                )
                st.plotly_chart(fig, use_container_width=True)

        st.subheader("Maintenance alerts")
        if not overdue_df.empty:
            st.error(f"{len(overdue_df)} equipment item(s) are overdue.")
            st.dataframe(overdue_df, hide_index=True, use_container_width=True)
        else:
            st.success("No equipment is overdue.")

        if not upcoming_df.empty:
            st.warning(f"{len(upcoming_df)} item(s) are due within the next 7 days.")
            st.dataframe(upcoming_df, hide_index=True, use_container_width=True)
        else:
            st.success("No maintenance is due in the next 7 days.")

        st.subheader("Recent maintenance activity")
        if maintenance_df.empty:
            st.info("No maintenance activity has been recorded yet.")
        else:
            st.dataframe(
                maintenance_df.head(10),
                hide_index=True,
                use_container_width=True,
            )

        total_spend = (
            float(maintenance_df["cost"].sum())
            if not maintenance_df.empty
            else 0.0
        )
        st.metric("Total maintenance spend", currency(total_spend))


# ============================================================
# Equipment management
# ============================================================

elif page == "Equipment":
    st.caption("Register, search, update, and remove equipment.")
    equipment_df = get_equipment()

    add_tab, edit_tab, delete_tab, list_tab = st.tabs(
        ["Add equipment", "Edit equipment", "Delete equipment", "Equipment list"]
    )

    with add_tab:
        with st.form("add_equipment_form"):
            name = st.text_input("Equipment name")
            category = st.selectbox("Category", CATEGORIES)
            location = st.text_input("Location")
            status = st.selectbox("Status", EQUIPMENT_STATUSES)
            last_date = st.date_input("Last maintenance", value=date.today())
            next_date = st.date_input(
                "Next scheduled maintenance",
                value=date.today() + timedelta(days=30),
            )
            submitted = st.form_submit_button("Register equipment", type="primary")

        if submitted:
            if not name.strip() or not location.strip():
                st.error("Equipment name and location cannot be blank.")
            elif next_date < last_date:
                st.error("Next maintenance cannot be earlier than last maintenance.")
            else:
                add_equipment(
                    name.strip(),
                    category,
                    location.strip(),
                    status,
                    last_date.isoformat(),
                    next_date.isoformat(),
                )
                set_flash("Equipment registered.")
                st.rerun()

    with edit_tab:
        equipment_df = get_equipment()
        if equipment_df.empty:
            st.info("Add equipment before editing.")
        else:
            selected_id = st.selectbox(
                "Choose equipment to edit",
                equipment_df["id"].tolist(),
                format_func=lambda value: (
                    f"ID {value} — "
                    f"{equipment_df.loc[equipment_df['id'] == value, 'name'].iloc[0]}"
                ),
                key="equipment_to_edit",
            )
            current = equipment_df.loc[equipment_df["id"] == selected_id].iloc[0]

            with st.form(f"edit_equipment_{selected_id}"):
                edit_name = st.text_input("Equipment name", value=current["name"])
                edit_category = st.selectbox(
                    "Category",
                    CATEGORIES,
                    index=CATEGORIES.index(current["category"])
                    if current["category"] in CATEGORIES else 0,
                )
                edit_location = st.text_input("Location", value=current["location"])
                edit_status = st.selectbox(
                    "Status",
                    EQUIPMENT_STATUSES,
                    index=EQUIPMENT_STATUSES.index(current["status"])
                    if current["status"] in EQUIPMENT_STATUSES else 0,
                )
                edit_last = st.date_input(
                    "Last maintenance",
                    value=date.fromisoformat(current["last_maintenance"]),
                )
                edit_next = st.date_input(
                    "Next scheduled maintenance",
                    value=date.fromisoformat(current["next_maintenance"]),
                )
                save_edit = st.form_submit_button("Save equipment changes")

            if save_edit:
                if not edit_name.strip() or not edit_location.strip():
                    st.error("Equipment name and location cannot be blank.")
                elif edit_next < edit_last:
                    st.error("Next maintenance cannot be earlier than last maintenance.")
                else:
                    update_equipment(
                        selected_id,
                        edit_name.strip(),
                        edit_category,
                        edit_location.strip(),
                        edit_status,
                        edit_last.isoformat(),
                        edit_next.isoformat(),
                    )
                    set_flash("Equipment updated.")
                    st.rerun()

    with delete_tab:
        equipment_df = get_equipment()
        if equipment_df.empty:
            st.info("There is no equipment to delete.")
        else:
            delete_id = st.selectbox(
                "Choose equipment to delete",
                equipment_df["id"].tolist(),
                format_func=lambda value: (
                    f"ID {value} — "
                    f"{equipment_df.loc[equipment_df['id'] == value, 'name'].iloc[0]}"
                ),
                key="equipment_to_delete",
            )
            st.warning(
                "Deleting equipment permanently deletes its related maintenance records."
            )
            confirm = st.checkbox(
                "I understand and want to permanently delete this equipment.",
                key="confirm_equipment_delete",
            )
            if st.button("Delete equipment", disabled=not confirm, type="secondary"):
                delete_equipment(delete_id)
                set_flash("Equipment and its related records were deleted.")
                st.rerun()

    with list_tab:
        equipment_df = get_equipment()
        if equipment_df.empty:
            st.info("No equipment has been registered.")
        else:
            search = st.text_input("Search by equipment name or ID")
            category_options = ["All"] + sorted(equipment_df["category"].unique())
            location_options = ["All"] + sorted(equipment_df["location"].unique())
            c1, c2, c3 = st.columns(3)
            category_filter = c1.selectbox("Category filter", category_options)
            location_filter = c2.selectbox("Location filter", location_options)
            status_filter = c3.multiselect(
                "Status filter",
                EQUIPMENT_STATUSES,
                default=EQUIPMENT_STATUSES,
            )

            filtered = equipment_df.copy()
            if search.strip():
                search_text = search.strip().lower()
                filtered = filtered[
                    filtered["name"].str.lower().str.contains(search_text, regex=False)
                    | filtered["id"].astype(str).str.contains(search_text, regex=False)
                ]
            if category_filter != "All":
                filtered = filtered[filtered["category"] == category_filter]
            if location_filter != "All":
                filtered = filtered[filtered["location"] == location_filter]
            filtered = filtered[filtered["status"].isin(status_filter)]

            st.dataframe(filtered, hide_index=True, use_container_width=True)
            st.caption(f"Showing {len(filtered)} of {len(equipment_df)} equipment items.")


# ============================================================
# Maintenance records
# ============================================================

elif page == "Maintenance":
    st.caption("Log service activity and manage maintenance history.")
    equipment_df = get_equipment()
    records_df = get_maintenance()

    if equipment_df.empty:
        st.warning("Register equipment before adding maintenance records.")
    else:
        add_tab, edit_tab, delete_tab, history_tab = st.tabs(
            ["Add record", "Edit record", "Delete record", "History"]
        )

        equipment_ids = equipment_df["id"].tolist()

        with add_tab:
            with st.form("add_maintenance_form"):
                equipment_id = st.selectbox(
                    "Equipment",
                    equipment_ids,
                    format_func=lambda value: (
                        f"ID {value} — "
                        f"{equipment_df.loc[equipment_df['id'] == value, 'name'].iloc[0]}"
                    ),
                )
                work_date = st.date_input("Maintenance date", value=date.today())
                next_date = st.date_input(
                    "Next maintenance date",
                    value=date.today() + timedelta(days=30),
                )
                work_type = st.selectbox("Maintenance type", MAINTENANCE_TYPES)
                description = st.text_area("Description of work")
                cost = st.number_input("Cost (₱)", min_value=0.0, step=100.0)
                record_status = st.selectbox("Record status", RECORD_STATUSES)
                status_after = st.selectbox(
                    "Equipment condition after work",
                    EQUIPMENT_STATUSES,
                )
                submitted = st.form_submit_button("Save maintenance record", type="primary")

            if submitted:
                if not description.strip():
                    st.error("Description cannot be blank.")
                elif next_date < work_date:
                    st.error("Next maintenance cannot be earlier than the work date.")
                elif cost < 0:
                    st.error("Cost cannot be negative.")
                else:
                    add_maintenance(
                        equipment_id,
                        work_date.isoformat(),
                        next_date.isoformat(),
                        work_type,
                        description.strip(),
                        cost,
                        record_status,
                        status_after,
                    )
                    set_flash("Maintenance record saved.")
                    st.rerun()

        with edit_tab:
            records_df = get_maintenance()
            if records_df.empty:
                st.info("There are no records to edit.")
            else:
                record_id = st.selectbox(
                    "Choose record to edit",
                    records_df["record_id"].tolist(),
                    format_func=lambda value: (
                        f"Record {value} — "
                        f"{records_df.loc[records_df['record_id'] == value, 'equipment'].iloc[0]}"
                    ),
                    key="maintenance_to_edit",
                )
                current = records_df.loc[
                    records_df["record_id"] == record_id
                ].iloc[0]

                with st.form(f"edit_maintenance_{record_id}"):
                    edit_equipment_id = st.selectbox(
                        "Equipment",
                        equipment_ids,
                        index=equipment_ids.index(int(current["equipment_id"])),
                        format_func=lambda value: (
                            f"ID {value} — "
                            f"{equipment_df.loc[equipment_df['id'] == value, 'name'].iloc[0]}"
                        ),
                    )
                    edit_work_date = st.date_input(
                        "Maintenance date",
                        value=date.fromisoformat(current["maintenance_date"]),
                    )
                    edit_next_date = st.date_input(
                        "Next maintenance date",
                        value=date.fromisoformat(current["next_maintenance"]),
                    )
                    edit_type = st.selectbox(
                        "Maintenance type",
                        MAINTENANCE_TYPES,
                        index=MAINTENANCE_TYPES.index(current["type"])
                        if current["type"] in MAINTENANCE_TYPES else 0,
                    )
                    edit_description = st.text_area(
                        "Description of work",
                        value=current["description"],
                    )
                    edit_cost = st.number_input(
                        "Cost (₱)",
                        min_value=0.0,
                        value=float(current["cost"]),
                        step=100.0,
                    )
                    edit_record_status = st.selectbox(
                        "Record status",
                        RECORD_STATUSES,
                        index=RECORD_STATUSES.index(current["record_status"])
                        if current["record_status"] in RECORD_STATUSES else 0,
                    )
                    edit_status_after = st.selectbox(
                        "Equipment condition after work",
                        EQUIPMENT_STATUSES,
                        index=EQUIPMENT_STATUSES.index(current["status_after"])
                        if current["status_after"] in EQUIPMENT_STATUSES else 0,
                    )
                    save_record = st.form_submit_button("Save record changes")

                if save_record:
                    if not edit_description.strip():
                        st.error("Description cannot be blank.")
                    elif edit_next_date < edit_work_date:
                        st.error("Next maintenance cannot be earlier than the work date.")
                    elif edit_cost < 0:
                        st.error("Cost cannot be negative.")
                    else:
                        update_maintenance(
                            record_id,
                            edit_equipment_id,
                            edit_work_date.isoformat(),
                            edit_next_date.isoformat(),
                            edit_type,
                            edit_description.strip(),
                            edit_cost,
                            edit_record_status,
                            edit_status_after,
                        )
                        set_flash("Maintenance record updated.")
                        st.rerun()

        with delete_tab:
            records_df = get_maintenance()
            if records_df.empty:
                st.info("There are no records to delete.")
            else:
                record_id = st.selectbox(
                    "Choose record to delete",
                    records_df["record_id"].tolist(),
                    format_func=lambda value: (
                        f"Record {value} — "
                        f"{records_df.loc[records_df['record_id'] == value, 'equipment'].iloc[0]}"
                    ),
                    key="maintenance_to_delete",
                )
                confirm = st.checkbox(
                    "I understand and want to permanently delete this record.",
                    key="confirm_maintenance_delete",
                )
                if st.button(
                    "Delete maintenance record",
                    disabled=not confirm,
                    type="secondary",
                ):
                    delete_maintenance(record_id)
                    set_flash(
                        "Maintenance record deleted. The equipment schedule remains as last saved."
                    )
                    st.rerun()

        with history_tab:
            records_df = get_maintenance()
            if records_df.empty:
                st.info("No maintenance records have been logged.")
            else:
                st.dataframe(
                    records_df,
                    hide_index=True,
                    use_container_width=True,
                )
                st.metric("Total recorded cost", currency(records_df["cost"].sum()))


# ============================================================
# Simulated live monitoring
# ============================================================

elif page == "Live Monitoring":
    st.caption("Demonstration readings only; these are not connected to real sensors.")
    equipment_df = get_equipment()

    if equipment_df.empty:
        st.info("Add equipment before opening the monitoring view.")
    else:
        selected_name = st.selectbox("Monitored equipment", equipment_df["name"].tolist())
        temperature = random.uniform(55, 110)
        pressure = random.uniform(2, 9)
        vibration = random.uniform(0.5, 8)
        speed = random.uniform(900, 1800)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Temperature", f"{temperature:.1f} °C")
        c2.metric("Pressure", f"{pressure:.1f} bar")
        c3.metric("Vibration", f"{vibration:.1f} mm/s")
        c4.metric("Speed", f"{speed:.0f} RPM")

        readings = pd.DataFrame(
            {
                "Sensor": ["Temperature", "Pressure", "Vibration", "Speed"],
                "Reading": [temperature, pressure, vibration, speed],
            }
        )
        fig = px.bar(
            readings,
            x="Sensor",
            y="Reading",
            color="Sensor",
            title=f"Simulated readings for {selected_name}",
        )
        st.plotly_chart(fig, use_container_width=True)

        if temperature > 100 or vibration > 7:
            st.error("Critical simulated reading. Inspect the equipment.")
        elif temperature > 85 or vibration > 4.5:
            st.warning("Elevated simulated reading. Consider scheduling an inspection.")
        else:
            st.success("Simulated readings are within the example operating range.")


# ============================================================
# Engineering calculators
# ============================================================

elif page == "Engineering Tools":
    st.caption("Simple planning calculations for reliability and maintenance costs.")

    reliability_tab, cost_tab = st.tabs(["MTBF and availability", "Cost estimate"])

    with reliability_tab:
        c1, c2, c3 = st.columns(3)
        hours = c1.number_input("Operating hours", min_value=1.0, value=1000.0)
        failures = c2.number_input("Number of failures", min_value=1, value=4)
        repair_hours = c3.number_input(
            "Average repair time (hours)",
            min_value=0.1,
            value=6.0,
        )

        mtbf = hours / failures
        availability = mtbf / (mtbf + repair_hours)
        a, b = st.columns(2)
        a.metric("Mean time between failures", f"{mtbf:,.1f} hours")
        b.metric("Estimated availability", f"{availability:.1%}")
        st.caption("Availability estimate = MTBF ÷ (MTBF + average repair time).")

    with cost_tab:
        c1, c2, c3 = st.columns(3)
        labor_hours = c1.number_input("Labor hours", min_value=0.0, value=4.0)
        hourly_rate = c2.number_input("Labor rate (₱/hour)", min_value=0.0, value=250.0)
        parts_cost = c3.number_input("Parts cost (₱)", min_value=0.0, value=1500.0)
        st.metric(
            "Estimated maintenance cost",
            currency(labor_hours * hourly_rate + parts_cost),
        )


# ============================================================
# Reports, import, and export
# ============================================================

elif page == "Reports & Import":
    st.caption("Review the records, import CSV files, and download backups.")
    equipment_df = get_equipment()
    maintenance_df = get_maintenance()

    c1, c2, c3 = st.columns(3)
    c1.metric("Equipment", len(equipment_df))
    c2.metric("Maintenance records", len(maintenance_df))
    c3.metric(
        "Maintenance spend",
        currency(maintenance_df["cost"].sum() if not maintenance_df.empty else 0),
    )

    equipment_tab, maintenance_tab, import_tab = st.tabs(
        ["Equipment CSV", "Maintenance CSV", "Import CSV"]
    )

    with equipment_tab:
        if equipment_df.empty:
            st.info("No equipment records to export.")
        else:
            st.dataframe(equipment_df, hide_index=True, use_container_width=True)
            st.download_button(
                "Download equipment CSV",
                equipment_df.to_csv(index=False).encode("utf-8"),
                file_name="maintenx_equipment.csv",
                mime="text/csv",
            )

    with maintenance_tab:
        if maintenance_df.empty:
            st.info("No maintenance records to export.")
        else:
            st.dataframe(maintenance_df, hide_index=True, use_container_width=True)
            st.download_button(
                "Download maintenance CSV",
                maintenance_df.to_csv(index=False).encode("utf-8"),
                file_name="maintenx_maintenance.csv",
                mime="text/csv",
            )

    with import_tab:
        st.markdown(
            """
            Import equipment first if you are also importing maintenance history.
            Maintenance rows must reference existing equipment IDs.
            If provided, IDs are preserved and duplicate IDs are rejected.
            """
        )

        equipment_file = st.file_uploader(
            "Choose equipment CSV",
            type=["csv"],
            key="equipment_csv_upload",
        )
        if st.button("Import equipment CSV") and equipment_file is not None:
            try:
                count = import_equipment_csv(equipment_file)
                set_flash(f"Imported {count} equipment record(s).")
                st.rerun()
            except Exception as error:
                st.error(f"Could not import equipment CSV: {error}")

        maintenance_file = st.file_uploader(
            "Choose maintenance CSV",
            type=["csv"],
            key="maintenance_csv_upload",
        )
        if st.button("Import maintenance CSV") and maintenance_file is not None:
            try:
                count = import_maintenance_csv(maintenance_file)
                set_flash(f"Imported {count} maintenance record(s).")
                st.rerun()
            except Exception as error:
                st.error(f"Could not import maintenance CSV: {error}")


# ============================================================
# About MaintenX
# ============================================================

elif page == "About":
    st.subheader("Equipment Maintenance Monitoring and Management System")
    st.write(
        "MaintenX helps a team keep an equipment register, plan service dates, "
        "record completed work, identify overdue assets, and review maintenance costs."
    )

    st.divider()
    left, right = st.columns(2)

    with left:
        st.markdown("### Project information")
        st.write("**Course:** BES 212 – Computer Fundamentals and Programming")
        st.write("**Project:** Python and Streamlit Engineering Mini-System")
        st.write("**Storage:** SQLite database")

    with right:
        st.markdown("### Development team")
        st.write("Menchy M. Tumboy")
        st.write("Marv Thomas Shalom B. Cuarenta")
        st.write("Friz Ivan P. Estoria")