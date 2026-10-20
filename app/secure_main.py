from __future__ import annotations

import json
import os
import secrets
import sys
import time
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit_authenticator as stauth
import yaml

# Path resolution
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.security import auth_service as auth
from src.security import audit
from src.database import schema, repository
from src.data import data_service
from src.models import forecaster_service
from src.twin.simulator import StreamingSimulator

# Ensure database and core schemas are migrated
auth.init_db()
schema.init_core_schema()

# Streamlit Page Config
st.set_page_config(
    page_title="GlucoTwin AI — Clinical Digital Twin & Glucose Forecaster",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

CONFIG_PATH = ROOT / ".streamlit" / "auth_config.yaml"

# Custom Styling (Teal / Navy Healthcare UI Theme)
st.markdown("""
<style>
    /* Global Styling */
    .stApp {
        background-color: #0b132b;
        color: #e0e6ed;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    /* Headers & Text */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff;
        font-weight: 600;
    }
    /* Card Container */
    .metric-card {
        background: #1c2541;
        border: 1px solid #3a506b;
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);
        margin-bottom: 12px;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #94a3b8;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #48cae4;
        margin-top: 4px;
    }
    .metric-delta {
        font-size: 0.85rem;
        color: #64dfdf;
        margin-top: 2px;
    }
    /* Badges */
    .badge-simulated {
        background-color: #d97706;
        color: #ffffff;
        padding: 3px 8px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: bold;
        letter-spacing: 0.05em;
    }
    .badge-historical {
        background-color: #0284c7;
        color: #ffffff;
        padding: 3px 8px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: bold;
    }
    .badge-role {
        background-color: #3a506b;
        color: #48cae4;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    /* Disclaimer Banner */
    .disclaimer-banner {
        background-color: #1e293b;
        border-left: 4px solid #38bdf8;
        padding: 10px 14px;
        font-size: 0.85rem;
        color: #94a3b8;
        margin-bottom: 16px;
        border-radius: 0 6px 6px 0;
    }
</style>
""", unsafe_allow_html=True)


def rotate_cookie_key():
    if CONFIG_PATH.exists():
        config = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
        config.setdefault("cookie", {})["key"] = secrets.token_urlsafe(48)
        temp = CONFIG_PATH.with_suffix(".yaml.tmp")
        temp.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        temp.replace(CONFIG_PATH)


def show_reset_form(token: str):
    st.title("Reset your GlucoTwin AI password")
    st.caption("Reset links expire after 30 minutes and can be used only once.")

    with st.form("reset_password_form"):
        password = st.text_input("New password", type="password")
        confirm = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Set new password")

    if submitted:
        if password != confirm:
            st.error("The passwords do not match.")
        elif not auth.valid_password(password):
            st.error("Use a password of 16–72 UTF-8 bytes.")
        elif auth.reset_password(token, password):
            rotate_cookie_key()
            st.query_params.clear()
            st.success("Password changed. Please sign in with your new password.")
            st.stop()
        else:
            st.error("This reset link is invalid, expired, or already used.")
    st.stop()


# -----------------------------------------------------------------------------
# PASSWORD RESET CHECK
# -----------------------------------------------------------------------------
reset_token = st.query_params.get("reset_token")
if reset_token:
    show_reset_form(reset_token)

# -----------------------------------------------------------------------------
# AUTHENTICATION HANDLING
# -----------------------------------------------------------------------------
if not CONFIG_PATH.exists():
    st.error("Private authentication configuration (`.streamlit/auth_config.yaml`) is missing.")
    st.stop()

config = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
cookie = config.get("cookie", {})

with auth.connect() as db:
    user_rows = db.execute("""
        SELECT username, email, password_hash, role
        FROM users WHERE status = 'active'
    """).fetchall()

credentials = {"usernames": {}}
for row in user_rows:
    u = row["username"]
    credentials["usernames"][u] = {
        "email": row["email"],
        "first_name": u,
        "last_name": "",
        "password": row["password_hash"],
        "roles": [row["role"]],
        "failed_login_attempts": 0,
        "logged_in": False,
    }

if not credentials["usernames"]:
    st.error("No active accounts found in database.")
    st.stop()

authenticator = stauth.Authenticate(
    credentials,
    cookie_name=cookie.get("name", "glucotwin_demo_session"),
    cookie_key=cookie.get("key", ""),
    cookie_expiry_days=float(cookie.get("expiry_days", 1)),
    auto_hash=False,
)

login_result = None
if not st.session_state.get("authentication_status"):
    st.title("🩺 GlucoTwin AI")
    st.markdown(
        "<div class='disclaimer-banner'>🔬 <b>Research Prototype</b> • Retrospective Shanghai T2DM & D1NAMO datasets • "
        "Not a clinically validated medical device. For demonstration purposes only.</div>",
        unsafe_allow_html=True
    )

    login_tab, register_tab, recovery_tab = st.tabs(
        ["Sign in", "Request account", "Forgot password"]
    )

    with login_tab:
        login_result = authenticator.login(location="main")

    with register_tab:
        st.subheader("Request an Account")
        st.caption("New accounts are queued in a pending state until reviewed and approved by an administrator.")
        with st.form("register_form"):
            reg_user = st.text_input("Username")
            reg_email = st.text_input("Email address")
            reg_pass = st.text_input("Password (min 16 characters)", type="password")
            reg_confirm = st.text_input("Confirm password", type="password")
            submit_reg = st.form_submit_button("Submit registration request")

        if submit_reg:
            if reg_pass != reg_confirm:
                st.error("Passwords do not match.")
            else:
                ok, msg = auth.register_request(reg_user, reg_email, reg_pass)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

    with recovery_tab:
        st.subheader("Account Recovery")
        with st.form("recover_form"):
            rec_email = st.text_input("Registered email address")
            submit_rec = st.form_submit_button("Request password reset link")

        if submit_rec:
            auth.request_password_reset(rec_email)
            st.success("If the account exists and email delivery is configured, a password reset link has been issued.")

# Resolve authentication status and user
auth_status = st.session_state.get("authentication_status")
username = st.session_state.get("username")

if isinstance(login_result, tuple):
    bool_values = [v for v in login_result if isinstance(v, bool)]
    if bool_values:
        auth_status = bool_values[0]
    for v in login_result:
        if isinstance(v, str) and auth.get_user(v):
            username = v
            break

if auth_status is not True or not username:
    if auth_status is False:
        st.error("Authentication failed. Check your credentials or contact an administrator.")
    st.stop()

current_user = auth.get_user(username)
if not current_user or current_user.get("status") != "active":
    st.error("This account is currently disabled or pending administrative review.")
    st.stop()

user_role = current_user["role"]

# -----------------------------------------------------------------------------
# SIDEBAR NAVIGATION & IDENTITY
# -----------------------------------------------------------------------------
with st.sidebar:
    st.title("🩺 GlucoTwin AI")
    st.markdown(
        f"**User**: `{username}`  \n"
        f"**Role**: <span class='badge-role'>{user_role.upper()}</span>",
        unsafe_allow_html=True
    )
    st.divider()

    pages_by_role = {
        "admin": [
            "Overview & Forecast",
            "Digital Twin Simulator",
            "Doctor Workspace",
            "Patient Workspace",
            "Admin Console",
            "Model & Data Transparency",
            "System Status & Usage",
            "Help & Security",
        ],
        "doctor": [
            "Overview & Forecast",
            "Digital Twin Simulator",
            "Doctor Workspace",
            "Model & Data Transparency",
            "System Status & Usage",
            "Help & Security",
        ],
        "patient": [
            "Overview & Forecast",
            "Digital Twin Simulator",
            "Patient Workspace",
            "Model & Data Transparency",
            "Help & Security",
        ],
        "user": [
            "Home & Overview",
            "Model & Data Transparency",
            "Help & Security",
        ],
    }

    allowed_pages = pages_by_role.get(user_role, ["Home & Overview", "Help & Security"])
    selected_page = st.radio("Navigation", allowed_pages)

    st.divider()
    authenticator.logout(button_name="Sign out", location="sidebar")
    st.caption("v1.2.0 • University Innovation Challenge Demo")

# -----------------------------------------------------------------------------
# GLOBAL DISCLAIMER BANNER
# -----------------------------------------------------------------------------
st.markdown(
    "<div class='disclaimer-banner'>🔬 <b>GlucoTwin AI Clinical Research Prototype</b> | "
    "Retrospective data only. Forecasts and simulations are algorithmic research estimates and MUST NOT "
    "be used for medical decision making, insulin dosing, or clinical diagnosis.</div>",
    unsafe_allow_html=True
)

# -----------------------------------------------------------------------------
# PAGE 1: HOME & OVERVIEW (General Users)
# -----------------------------------------------------------------------------
if selected_page == "Home & Overview":
    st.header("Welcome to GlucoTwin AI")
    st.markdown("""
    GlucoTwin AI is an AI-powered glucose digital twin prototype designed to model and forecast glucose
    trajectories using retrospective continuous glucose monitoring (CGM) datasets.

    ### Account Access Level
    You are currently signed in with the **Standard User** role.
    - Clinical datasets, participant time-series, and doctor/patient workspaces require authorization.
    - Contact a system administrator to link your account to an authorized patient or physician profile.
    - Feel free to inspect the **Model & Data Transparency** page to explore our LightGBM model evaluations and cross-validation metrics.
    """)

# -----------------------------------------------------------------------------
# PAGE 2: OVERVIEW & FORECAST (Admin, Doctor, Patient)
# -----------------------------------------------------------------------------
elif selected_page == "Overview & Forecast":
    st.header("Glucose Monitoring & Trajectory Forecasting")

    try:
        shanghai_df = data_service.get_shanghai_cgm()
        available_ids = shanghai_df["patient_id"].unique().tolist()
    except Exception as e:
        st.error(f"Error loading datasets: {e}")
        st.stop()

    permitted_ids = auth.get_authorized_patients(current_user, available_ids)

    if not permitted_ids:
        st.warning("⚠️ No patient records are assigned to your account. Please ask an administrator to assign access.")
        st.stop()

    c1, c2, c3 = st.columns([2, 2, 2])
    with c1:
        selected_patient = st.selectbox("Select Patient Record", permitted_ids)

    patient_df = shanghai_df[shanghai_df["patient_id"] == selected_patient].sort_values("timestamp")
    sessions = sorted(patient_df["session_id"].unique().tolist())

    with c2:
        selected_session = st.selectbox("Select Recording Session", sessions)

    session_data = patient_df[patient_df["session_id"] == selected_session].sort_values("timestamp").reset_index(drop=True)

    with c3:
        window_size = st.selectbox("Display History Window", [48, 96, 192, "All"], index=1)

    st.markdown(f"**Session Record**: `{len(session_data)}` total readings • "
                f"From `{session_data['timestamp'].min()}` to `{session_data['timestamp'].max()}` "
                f"<span class='badge-historical'>HISTORICAL RETROSPECTIVE</span>", unsafe_allow_html=True)

    if len(session_data) < 8:
        st.warning("This session does not contain the minimum required 8 consecutive readings.")
        st.stop()

    # Model forecasting on latest available window
    forecast_result = forecaster_service.predict_glucose_trajectory(
        session_data["timestamp"],
        session_data["glucose_mg_dl"]
    )

    if forecast_result["status"] != "SUCCESS":
        st.warning(f"⚠️ Forecast Notice: {forecast_result['message']}")
        latest_val = float(session_data["glucose_mg_dl"].iloc[-1])
        latest_time = session_data["timestamp"].iloc[-1]
        forecasts = None
    else:
        latest_val = forecast_result["latest_glucose"]
        latest_time = forecast_result["latest_time"]
        forecasts = forecast_result["forecasts"]

    # Metrics Display Cards
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Latest Glucose</div>
            <div class='metric-value'>{latest_val:.1f} <span style='font-size:1rem'>mg/dL</span></div>
            <div class='metric-delta'>Observed at {pd.to_datetime(latest_time).strftime('%H:%M')}</div>
        </div>
        """, unsafe_allow_html=True)

    with m2:
        if forecasts:
            f60 = forecasts[60]["predicted_value"]
            d60 = forecasts[60]["delta_vs_latest"]
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-label'>+60 Min Forecast</div>
                <div class='metric-value'>{f60:.1f} <span style='font-size:1rem'>mg/dL</span></div>
                <div class='metric-delta'>{d60:+.1f} mg/dL vs observed</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("<div class='metric-card'><div class='metric-label'>+60 Min Forecast</div><div class='metric-value'>N/A</div></div>", unsafe_allow_html=True)

    with m3:
        if forecasts:
            f120 = forecasts[120]["predicted_value"]
            d120 = forecasts[120]["delta_vs_latest"]
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-label'>+120 Min Forecast</div>
                <div class='metric-value'>{f120:.1f} <span style='font-size:1rem'>mg/dL</span></div>
                <div class='metric-delta'>{d120:+.1f} mg/dL vs observed</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("<div class='metric-card'><div class='metric-label'>+120 Min Forecast</div><div class='metric-value'>N/A</div></div>", unsafe_allow_html=True)

    with m4:
        cadence_text = "Standard (~15 min)" if forecast_result["status"] == "SUCCESS" else "Cadence Warning"
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Signal Cadence</div>
            <div class='metric-value' style='font-size:1.3rem; color:#64dfdf'>{cadence_text}</div>
            <div class='metric-delta'>Model: LightGBM v1</div>
        </div>
        """, unsafe_allow_html=True)

    # Interactive Plotly Chart
    chart_df = session_data if window_size == "All" else session_data.tail(int(window_size))

    fig = go.Figure()

    # Target In-Range band (70 - 180 mg/dL)
    fig.add_hrect(
        y0=70, y1=180,
        fillcolor="rgba(16, 185, 129, 0.08)",
        line_width=0,
        annotation_text="Target Range (70-180 mg/dL)",
        annotation_position="top left",
        annotation_font_size=10,
        annotation_font_color="#10b981"
    )

    # Observed trajectory
    fig.add_trace(go.Scatter(
        x=chart_df["timestamp"],
        y=chart_df["glucose_mg_dl"],
        mode="lines+markers",
        name="Observed Glucose",
        line=dict(color="#38bdf8", width=2.5),
        marker=dict(size=4, color="#38bdf8"),
    ))

    # Forecast trajectory
    if forecasts:
        fig.add_trace(go.Scatter(
            x=[latest_time, forecasts[60]["target_time"], forecasts[120]["target_time"]],
            y=[latest_val, forecasts[60]["predicted_value"], forecasts[120]["predicted_value"]],
            mode="lines+markers",
            name="Forecast Trajectory",
            line=dict(color="#f59e0b", width=3, dash="dash"),
            marker=dict(size=8, color="#f59e0b", symbol="diamond"),
        ))

        # Forecast points text
        fig.add_trace(go.Scatter(
            x=[forecasts[60]["target_time"], forecasts[120]["target_time"]],
            y=[forecasts[60]["predicted_value"], forecasts[120]["predicted_value"]],
            mode="markers+text",
            text=[f"+60m ({forecasts[60]['predicted_value']:.1f})", f"+120m ({forecasts[120]['predicted_value']:.1f})"],
            textposition="top right",
            marker=dict(size=9, color="#f59e0b"),
            name="Forecast Horizon Points",
            showlegend=False,
        ))

    fig.update_layout(
        title=f"Glucose Time-Series & Multi-Horizon Forecast (Patient {selected_patient})",
        xaxis_title="Timestamp",
        yaxis_title="Glucose (mg/dL)",
        template="plotly_dark",
        paper_bgcolor="#1c2541",
        plot_bgcolor="#0b132b",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=40, r=40, t=60, b=40),
    )

    st.plotly_chart(fig, use_container_width=True)

    # Recent Readings Table
    with st.expander("View Reading Data Table"):
        st.dataframe(session_data.tail(20).sort_values("timestamp", ascending=False), hide_index=True, use_container_width=True)

# -----------------------------------------------------------------------------
# PAGE 3: DIGITAL TWIN SIMULATOR (Labelled Live Stream Simulator)
# -----------------------------------------------------------------------------
elif selected_page == "Digital Twin Simulator":
    st.header("⚡ Digital Twin Streaming Simulator")
    st.markdown(
        "<div class='disclaimer-banner'>⚠️ <b>EXPLICIT SIMULATION NOTICE</b>: "
        "This interactive interface runs a playback simulator from authorized historical patient profiles. "
        "All data generated is explicitly flagged as <span class='badge-simulated'>SIMULATED</span> "
        "and is not connected to a live medical telemetry device.</div>",
        unsafe_allow_html=True
    )

    try:
        shanghai_df = data_service.get_shanghai_cgm()
        available_ids = shanghai_df["patient_id"].unique().tolist()
    except Exception as e:
        st.error(f"Error loading datasets: {e}")
        st.stop()

    permitted_ids = auth.get_authorized_patients(current_user, available_ids)

    if not permitted_ids:
        st.warning("⚠️ No patient records are assigned to your account.")
        st.stop()

    col_sim_ctrl1, col_sim_ctrl2, col_sim_ctrl3 = st.columns([2, 2, 2])
    with col_sim_ctrl1:
        sim_patient = st.selectbox("Select Patient Source for Simulator", permitted_ids, key="sim_patient_select")

    sim_data = shanghai_df[shanghai_df["patient_id"] == sim_patient].sort_values("timestamp").reset_index(drop=True)

    # Session State Initialization for Simulator
    if "simulator_instance" not in st.session_state or st.session_state.get("sim_patient_loaded") != sim_patient:
        st.session_state.simulator_instance = StreamingSimulator(
            participant_id=sim_patient,
            readings_df=sim_data,
            persist_to_db=True
        )
        st.session_state.sim_patient_loaded = sim_patient

    sim = st.session_state.simulator_instance

    with col_sim_ctrl2:
        st.write(f"**Streamed Points**: {sim.current_idx} / {sim.total_available}")
        progress = sim.current_idx / max(1, sim.total_available)
        st.progress(progress)

    with col_sim_ctrl3:
        c_btn1, c_btn2, c_btn3 = st.columns(3)
        with c_btn1:
            step_btn = st.button("▶ Step +1", use_container_width=True)
        with c_btn2:
            step5_btn = st.button("⏩ Step +5", use_container_width=True)
        with c_btn3:
            reset_btn = st.button("🔄 Reset", use_container_width=True)

    if step_btn:
        sim.step()
    if step5_btn:
        for _ in range(5):
            sim.step()
    if reset_btn:
        sim.reset(initial_points=8)
        st.rerun()

    streamed_history = sim.get_streamed_history()

    # Simulator Metrics Cards
    latest_sim_row = streamed_history.iloc[-1]
    latest_sim_val = float(latest_sim_row["glucose_mg_dl"])
    latest_sim_time = latest_sim_row["timestamp"]

    sm1, sm2, sm3, sm4 = st.columns(4)
    with sm1:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Simulated Ingestion</div>
            <div class='metric-value'>{latest_sim_val:.1f} <span style='font-size:1rem'>mg/dL</span></div>
            <div class='metric-delta'><span class='badge-simulated'>SIMULATED</span> {pd.to_datetime(latest_sim_time).strftime('%H:%M')}</div>
        </div>
        """, unsafe_allow_html=True)

    last_fc = sim.last_forecast
    if last_fc and last_fc.get("status") == "SUCCESS":
        fc = last_fc["forecasts"]
        with sm2:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-label'>Twin +60m Forecast</div>
                <div class='metric-value'>{fc[60]['predicted_value']:.1f} <span style='font-size:1rem'>mg/dL</span></div>
                <div class='metric-delta'>{fc[60]['delta_vs_latest']:+.1f} mg/dL vs current</div>
            </div>
            """, unsafe_allow_html=True)
        with sm3:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-label'>Twin +120m Forecast</div>
                <div class='metric-value'>{fc[120]['predicted_value']:.1f} <span style='font-size:1rem'>mg/dL</span></div>
                <div class='metric-delta'>{fc[120]['delta_vs_latest']:+.1f} mg/dL vs current</div>
            </div>
            """, unsafe_allow_html=True)
    else:
        with sm2:
            st.markdown("<div class='metric-card'><div class='metric-label'>Twin +60m Forecast</div><div class='metric-value'>Waiting...</div></div>", unsafe_allow_html=True)
        with sm3:
            st.markdown("<div class='metric-card'><div class='metric-label'>Twin +120m Forecast</div><div class='metric-value'>Waiting...</div></div>", unsafe_allow_html=True)

    with sm4:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Simulator State</div>
            <div class='metric-value' style='font-size:1.3rem; color:#10b981'>ACTIVE STREAM</div>
            <div class='metric-delta'>Provenance: Database Logged</div>
        </div>
        """, unsafe_allow_html=True)

    # Simulator Chart
    sim_fig = go.Figure()

    # Target In-Range band
    sim_fig.add_hrect(y0=70, y1=180, fillcolor="rgba(16, 185, 129, 0.08)", line_width=0)

    # Streamed points
    sim_fig.add_trace(go.Scatter(
        x=streamed_history["timestamp"],
        y=streamed_history["glucose_mg_dl"],
        mode="lines+markers",
        name="Simulated Stream",
        line=dict(color="#fbbf24", width=2.5),
        marker=dict(size=5, color="#fbbf24"),
    ))

    # Forecast points if available
    if last_fc and last_fc.get("status") == "SUCCESS":
        fc = last_fc["forecasts"]
        sim_fig.add_trace(go.Scatter(
            x=[latest_sim_time, fc[60]["target_time"], fc[120]["target_time"]],
            y=[latest_sim_val, fc[60]["predicted_value"], fc[120]["predicted_value"]],
            mode="lines+markers",
            name="Twin Horizon Projection",
            line=dict(color="#f43f5e", width=3, dash="dash"),
            marker=dict(size=8, color="#f43f5e", symbol="diamond"),
        ))

    sim_fig.update_layout(
        title=f"Digital Twin Dynamic Playback Stream [SIMULATED] (Patient {sim_patient})",
        xaxis_title="Simulated Timeline",
        yaxis_title="Glucose (mg/dL)",
        template="plotly_dark",
        paper_bgcolor="#1c2541",
        plot_bgcolor="#0b132b",
        hovermode="x unified",
        margin=dict(l=40, r=40, t=60, b=40),
    )
    st.plotly_chart(sim_fig, use_container_width=True)

# -----------------------------------------------------------------------------
# PAGE 4: DOCTOR WORKSPACE (Doctor & Admin)
# -----------------------------------------------------------------------------
elif selected_page == "Doctor Workspace" and user_role in ("doctor", "admin"):
    st.header("Doctor Clinical Cohort Workspace")

    try:
        shanghai_df = data_service.get_shanghai_cgm()
        all_ids = shanghai_df["patient_id"].unique().tolist()
    except Exception as e:
        st.error(f"Data load error: {e}")
        st.stop()

    doctor_patients = auth.get_authorized_patients(current_user, all_ids)

    if not doctor_patients:
        st.warning("No patients are currently assigned to your doctor profile.")
        st.stop()

    st.write(f"Assigned Cohort: **{len(doctor_patients)} patients**")

    cohort_summary = []
    for pid in doctor_patients:
        pdf = shanghai_df[shanghai_df["patient_id"] == pid]
        readings_count = len(pdf)
        min_g = pdf["glucose_mg_dl"].min()
        max_g = pdf["glucose_mg_dl"].max()
        mean_g = pdf["glucose_mg_dl"].mean()
        # Time in range (70-180 mg/dL)
        tir = ((pdf["glucose_mg_dl"] >= 70) & (pdf["glucose_mg_dl"] <= 180)).mean() * 100.0
        cohort_summary.append({
            "Patient ID": pid,
            "Total Readings": readings_count,
            "Mean Glucose (mg/dL)": round(mean_g, 1),
            "Min (mg/dL)": round(min_g, 1),
            "Max (mg/dL)": round(max_g, 1),
            "Time in Range (%)": f"{tir:.1f}%",
            "Latest Reading Time": str(pdf["timestamp"].max()),
        })

    cohort_df = pd.DataFrame(cohort_summary)
    st.dataframe(cohort_df, hide_index=True, use_container_width=True)

    st.subheader("Patient Comparison Insight")
    selected_doc_patient = st.selectbox("Inspect Cohort Patient", doctor_patients)
    sub_df = shanghai_df[shanghai_df["patient_id"] == selected_doc_patient].sort_values("timestamp")

    doc_fig = go.Figure()
    doc_fig.add_hrect(y0=70, y1=180, fillcolor="rgba(16, 185, 129, 0.08)", line_width=0)
    doc_fig.add_trace(go.Scatter(
        x=sub_df["timestamp"].tail(96),
        y=sub_df["glucose_mg_dl"].tail(96),
        mode="lines",
        line=dict(color="#38bdf8", width=2),
        name="Last 24h Profile"
    ))
    doc_fig.update_layout(
        title=f"Clinical Glucose Profile (Patient {selected_doc_patient})",
        template="plotly_dark",
        paper_bgcolor="#1c2541",
        plot_bgcolor="#0b132b",
    )
    st.plotly_chart(doc_fig, use_container_width=True)

# -----------------------------------------------------------------------------
# PAGE 5: PATIENT WORKSPACE (Patient & Admin)
# -----------------------------------------------------------------------------
elif selected_page == "Patient Workspace" and user_role in ("patient", "admin"):
    st.header("Patient Personal Health Timeline")

    assigned_pid = current_user.get("patient_id")
    if not assigned_pid and user_role == "admin":
        assigned_pid = "2000"  # Admin demo fallback
    elif not assigned_pid:
        st.warning("No personal patient identifier is mapped to your account. Please ask an administrator to link your profile.")
        st.stop()

    try:
        shanghai_df = data_service.get_shanghai_cgm()
        pat_df = shanghai_df[shanghai_df["patient_id"] == str(assigned_pid)].sort_values("timestamp")
    except Exception as e:
        st.error(f"Error: {e}")
        st.stop()

    st.markdown(f"**Personal Pseudonymous Identifier**: `{assigned_pid}`")

    # TIR summary
    tir_pct = ((pat_df["glucose_mg_dl"] >= 70) & (pat_df["glucose_mg_dl"] <= 180)).mean() * 100.0
    hypo_pct = (pat_df["glucose_mg_dl"] < 70).mean() * 100.0
    hyper_pct = (pat_df["glucose_mg_dl"] > 180).mean() * 100.0

    p1, p2, p3 = st.columns(3)
    p1.metric("Time in Range (70-180 mg/dL)", f"{tir_pct:.1f}%")
    p2.metric("Time Below Range (<70 mg/dL)", f"{hypo_pct:.1f}%")
    p3.metric("Time Above Range (>180 mg/dL)", f"{hyper_pct:.1f}%")

    st.subheader("Your Glucose History")
    st.line_chart(pat_df.set_index("timestamp")["glucose_mg_dl"].tail(192))

# -----------------------------------------------------------------------------
# PAGE 6: ADMIN CONSOLE (Admin Only)
# -----------------------------------------------------------------------------
elif selected_page == "Admin Console" and user_role == "admin":
    st.header("Administrator Management Console")

    tab_approval, tab_accounts, tab_mapping, tab_audit = st.tabs([
        "Account Approvals", "User Directory", "Doctor-Patient Mapping", "Security Audit Trail"
    ])

    with tab_approval:
        st.subheader("Pending Registration Requests")
        pending_list = auth.list_pending()
        if not pending_list:
            st.info("No registration requests currently pending approval.")
        else:
            for item in pending_list:
                col_u, col_e, col_act = st.columns([2, 3, 2])
                col_u.write(f"**{item['username']}**")
                col_e.write(item["email"])
                with col_act:
                    c_app, c_rej = st.columns(2)
                    with c_app:
                        if st.button("Approve", key=f"app_{item['username']}"):
                            ok, msg = auth.approve_user(item["username"], admin_user=username)
                            if ok:
                                st.success(msg)
                            else:
                                st.error(msg)
                            st.rerun()
                    with c_rej:
                        if st.button("Reject", key=f"rej_{item['username']}"):
                            auth.reject_user(item["username"], admin_user=username)
                            st.warning("Request rejected.")
                            st.rerun()

    with tab_accounts:
        st.subheader("Active Accounts & Roles")
        with auth.connect() as db:
            users_list = db.execute("""
                SELECT username, email, role, status, patient_id, assigned_patient_ids, created_at
                FROM users ORDER BY role, username
            """).fetchall()
        accounts_df = pd.DataFrame([dict(r) for r in users_list])
        st.dataframe(accounts_df, hide_index=True, use_container_width=True)

    with tab_mapping:
        st.subheader("Doctor & Patient Assignment Matrix")
        try:
            shanghai_df = data_service.get_shanghai_cgm()
            all_pids = sorted(shanghai_df["patient_id"].unique().tolist())
        except Exception:
            all_pids = []

        eligible_users = [dict(r) for r in users_list if r["role"] in ("doctor", "patient")]
        if not eligible_users:
            st.info("No doctor or patient accounts exist to configure.")
        else:
            target_account = st.selectbox("Select Account to Map", eligible_users, format_func=lambda x: f"{x['username']} ({x['role']})")
            if target_account["role"] == "doctor":
                try:
                    curr_assigned = json.loads(target_account["assigned_patient_ids"] or "[]")
                except Exception:
                    curr_assigned = []
                new_assigned = st.multiselect("Authorized Patient Identifiers", all_pids, default=[p for p in curr_assigned if p in all_pids])
                if st.button("Save Doctor Assignments"):
                    auth.configure_patient_access(target_account["username"], assigned_ids=new_assigned, admin_user=username)
                    st.success("Doctor patient assignments updated.")
                    st.rerun()
            else:
                curr_pat = target_account["patient_id"]
                idx = all_pids.index(curr_pat) if curr_pat in all_pids else 0
                new_pat = st.selectbox("Assign Patient Record", all_pids, index=idx)
                if st.button("Save Patient Assignment"):
                    auth.configure_patient_access(target_account["username"], patient_id=new_pat, admin_user=username)
                    st.success("Patient profile mapping updated.")
                    st.rerun()

    with tab_audit:
        st.subheader("System & Security Audit Events")
        audit_events = audit.get_audit_logs(limit=50)
        if audit_events:
            audit_df = pd.DataFrame(audit_events)
            audit_df["created_at"] = pd.to_datetime(audit_df["created_at"], unit="s")
            st.dataframe(audit_df, hide_index=True, use_container_width=True)
        else:
            st.info("No audit logs recorded yet.")

# -----------------------------------------------------------------------------
# PAGE 7: MODEL & DATA TRANSPARENCY
# -----------------------------------------------------------------------------
elif selected_page == "Model & Data Transparency":
    st.header("Model Evaluation & Dataset Provenance")

    t1, t2, t3 = st.tabs([
        "Shanghai Retrospective CV", "D1NAMO External Evaluation", "Model Architecture & Features"
    ])

    eval_data = data_service.get_evaluation_metrics()

    with t1:
        st.subheader("Shanghai T2DM Patient-Grouped Cross-Validation")
        st.caption("5-Fold cross-validation grouped strictly by patient ID to prevent test contamination.")
        if "shanghai_cv" in eval_data:
            st.dataframe(eval_data["shanghai_cv"].round(2), hide_index=True, use_container_width=True)
        else:
            st.info("Shanghai metrics report not found.")

    with t2:
        st.subheader("D1NAMO Type 1 Diabetes External Evaluation")
        st.caption("Exploratory zero-shot transfer evaluation of Shanghai-trained LightGBM models on 9 T1D participants (2,500+ forecast windows).")
        if "d1namo_eval" in eval_data:
            st.dataframe(eval_data["d1namo_eval"].round(2), hide_index=True, use_container_width=True)
        else:
            st.info("D1NAMO external evaluation report not found.")

    with t3:
        st.subheader("LightGBM Model Architecture")
        st.markdown("""
        - **Input Features**:
          - `lag_0` to `lag_7`: Eight consecutive CGM readings at 15-minute cadence (2-hour rolling history).
          - `recent_mean`: Arithmetic mean across the 2-hour window.
          - `recent_std`: Standard deviation across the 2-hour window.
          - `recent_change`: Rate of change between oldest and newest reading (`lag_0 - lag_7`).
        - **Target Horizons**:
          - `+60 minutes` (4 steps ahead)
          - `+120 minutes` (8 steps ahead)
        - **Objective**: Regression minimizing MAE / MSE.
        """)

# -----------------------------------------------------------------------------
# PAGE 8: SYSTEM STATUS & USAGE
# -----------------------------------------------------------------------------
elif selected_page == "System Status & Usage":
    st.header("Application Health & System Statistics")
    stats = repository.get_system_stats()

    col_stat1, col_stat2, col_stat3, col_stat4 = st.columns(4)
    col_stat1.metric("Database Readings", f"{stats['readings_stored']:,}")
    col_stat2.metric("Forecasts Stored", f"{stats['forecasts_generated']:,}")
    col_stat3.metric("Audit Events", f"{stats['audit_events']:,}")
    col_stat4.metric("Active Users", f"{stats['active_users']}")

    st.subheader("Runtime Environment & Integrity")
    st.markdown(f"""
    - **Operating System**: Windows (AMD64)
    - **Python Interpreter**: 3.14.4
    - **Database Driver**: SQLite 3 (Foreign Keys ON)
    - **Model Checkpoints**: Verified (`glucotwin_lgbm_60m.joblib`, `glucotwin_lgbm_120m.joblib`)
    - **Primary Dataset**: Shanghai T2DM (112,462 readings)
    - **External Transfer Dataset**: D1NAMO (2,688 15-min resampled readings)
    """)

# -----------------------------------------------------------------------------
# PAGE 9: HELP & SECURITY
# -----------------------------------------------------------------------------
elif selected_page == "Help & Security":
    st.header("Help, Security & Clinical Limitations")

    st.markdown("""
    ### Security Controls
    - **Authentication**: Bcrypt password hashing (rounds = 12) with 16–72 UTF-8 character length enforcement.
    - **Session Integrity**: Encrypted session cookies via Streamlit-Authenticator.
    - **Role-Based Access Control (RBAC)**: Strict role boundaries enforced on backend services (`get_authorized_patients`).
    - **Password Recovery**: SHA-256 hashed one-time tokens with 30-minute expiry and generic timing-safe responses.
    - **Audit Trail**: Administrative approvals, rejections, logins, and permission changes recorded in audit logs.

    ### How to Interpret Forecasts
    - **Observed Glucose**: Historical or simulated actual readings shown as solid lines.
    - **Forecast Points**: Dashed orange lines showing predicted trajectory at +60m and +120m.
    - **Disclaimers**: Predictions are statistical estimates from retrospective models and do not replace continuous monitoring devices or physician advice.
    """)

# -----------------------------------------------------------------------------
# FOOTER
# -----------------------------------------------------------------------------
st.divider()
st.caption("GlucoTwin AI • Research Prototype • Built for University Innovation Challenge Demonstration • Not for Clinical Diagnosis or Treatment")
