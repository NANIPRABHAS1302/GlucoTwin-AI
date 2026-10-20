from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "cgm_readings.csv"
METRICS_PATH = ROOT / "reports" / "forecast_metrics.csv"
MODEL_DIR = ROOT / "models"

st.set_page_config(
    page_title="GlucoTwin AI",
    page_icon="🩺",
    layout="wide",
)

@st.cache_data
def load_data():
    data = pd.read_csv(DATA_PATH, parse_dates=["timestamp"])
    data["patient_id"] = data["patient_id"].astype(str)
    return data.sort_values(["patient_id", "session_id", "timestamp"])

@st.cache_data
def load_metrics():
    return pd.read_csv(METRICS_PATH)

@st.cache_resource
def load_models():
    return {
        60: joblib.load(MODEL_DIR / "glucotwin_lgbm_60m.joblib"),
        120: joblib.load(MODEL_DIR / "glucotwin_lgbm_120m.joblib"),
    }

st.title("🩺 GlucoTwin AI")
st.subheader("An exploratory digital twin for glucose forecasting")
st.caption(
    "Research prototype • Retrospective data • Not for diagnosis or treatment decisions"
)

try:
    data = load_data()
    metrics = load_metrics()
    models = load_models()
except Exception as exc:
    st.error(f"Could not load project data or models: {exc}")
    st.stop()

with st.sidebar:
    st.header("Digital Twin")
    patient_ids = sorted(data["patient_id"].unique())
    patient = st.selectbox("Select patient", patient_ids)

    patient_data = data[data["patient_id"] == patient]
    sessions = sorted(patient_data["session_id"].unique())
    session = st.selectbox("Select recording session", sessions)

    st.caption("Forecasts use the latest eight valid readings in this session.")

recording = (
    patient_data[patient_data["session_id"] == session]
    .sort_values("timestamp")
    .copy()
)

st.markdown(
    "**Selected recording:** "
    f"{len(recording):,} readings · "
    f"{recording['timestamp'].min()} to {recording['timestamp'].max()}"
)

if len(recording) < 8:
    st.warning("This recording does not contain enough readings to forecast.")
    st.stop()

history = recording.tail(8).copy()
minutes = history["timestamp"].diff().dropna().dt.total_seconds() / 60

if not minutes.between(13, 17).all():
    st.warning(
        "The latest eight readings are not consistently spaced about 15 minutes "
        "apart. Select another session; a forecast is withheld for this recording."
    )
    st.stop()

values = history["glucose_mg_dl"].to_numpy(dtype=float)
features = {
    **{f"lag_{i}": values[::-1][i] for i in range(8)},
    "recent_mean": float(np.mean(values)),
    "recent_std": float(np.std(values)),
    "recent_change": float(values[-1] - values[0]),
}
latest_time = history["timestamp"].iloc[-1]
latest_glucose = float(values[-1])

predictions = {}
for horizon in (60, 120):
    bundle = models[horizon]
    X = pd.DataFrame(
        [[features[name] for name in bundle["feature_cols"]]],
        columns=bundle["feature_cols"],
    )
    predictions[horizon] = float(bundle["model"].predict(X)[0])

col1, col2, col3 = st.columns(3)
col1.metric("Latest observed glucose", f"{latest_glucose:.1f} mg/dL")
col2.metric(
    "Forecast · +60 min",
    f"{predictions[60]:.1f} mg/dL",
    f"{predictions[60] - latest_glucose:+.1f} vs latest",
)
col3.metric(
    "Forecast · +120 min",
    f"{predictions[120]:.1f} mg/dL",
    f"{predictions[120] - latest_glucose:+.1f} vs latest",
)

st.info(
    "Forecasts are model estimates, not measured future glucose. "
    "No calibrated prediction intervals are available yet."
)

st.subheader("Glucose history and forecast")
chart_history = recording.tail(96)

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=chart_history["timestamp"],
    y=chart_history["glucose_mg_dl"],
    mode="lines",
    name="Observed glucose",
))
fig.add_trace(go.Scatter(
    x=[latest_time, latest_time + pd.Timedelta(minutes=60),
       latest_time + pd.Timedelta(minutes=120)],
    y=[latest_glucose, predictions[60], predictions[120]],
    mode="lines+markers",
    line=dict(dash="dash"),
    name="Forecast path",
))
fig.add_trace(go.Scatter(
    x=[latest_time + pd.Timedelta(minutes=60),
       latest_time + pd.Timedelta(minutes=120)],
    y=[predictions[60], predictions[120]],
    mode="markers+text",
    text=["+60 min", "+120 min"],
    textposition="top center",
    name="Forecast points",
))
fig.update_layout(
    xaxis_title="Time",
    yaxis_title="Glucose (mg/dL)",
    hovermode="x unified",
    legend=dict(orientation="h"),
)
st.plotly_chart(fig, use_container_width=True)

st.subheader("Held-out patient evaluation")
st.caption(
    "These retrospective test metrics are from patients held out during model "
    "training; they are not clinical validation."
)
display_metrics = metrics[
    ["horizon_minutes", "test_patients", "persistence_MAE",
     "lightgbm_MAE", "persistence_RMSE", "lightgbm_RMSE"]
].copy()
display_metrics.columns = [
    "Horizon (min)", "Test patients", "Baseline MAE",
    "LightGBM MAE", "Baseline RMSE", "LightGBM RMSE"
]
st.dataframe(display_metrics.round(2), hide_index=True, use_container_width=True)

st.subheader("About this prototype")
st.markdown(
    "- Forecast horizons: 60 and 120 minutes.\n"
    "- Model: LightGBM using the eight latest glucose readings and derived "
    "summary features.\n"
    "- Dataset: retrospective Shanghai T2DM CGM recordings.\n"
    "- Meal and medication effects are not explicitly modeled.\n"
    "- Filename-derived patient identifiers remain subject to dataset-documentation "
    "verification.\n"
    "- Not validated for clinical use; do not use these estimates to change "
    "medication or treatment."
)
