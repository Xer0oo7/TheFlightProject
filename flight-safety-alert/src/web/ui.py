"""Streamlit web UI for Flight Safety Alert system."""

import sys
import logging
from pathlib import Path

import streamlit as st
import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Flight Safety Alert",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("✈️ Flight Safety Alert System")
st.markdown("Machine Learning-based Aircraft Collision Prediction")

# Sidebar
with st.sidebar:
    st.header("Settings")
    mode = st.radio(
        "Select Mode:",
        ["Real-time Prediction", "Batch Analysis", "System Status"]
    )
    api_url = st.text_input("API URL:", value=API_URL)

# Main content
if mode == "Real-time Prediction":
    st.header("Real-time Flight Pair Prediction")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Flight 1")
        f1_id = st.text_input("Flight ID 1", value="AA123")
        f1_lat = st.number_input("Latitude 1", value=40.7128, min_value=-90.0, max_value=90.0)
        f1_lon = st.number_input("Longitude 1", value=-74.0060, min_value=-180.0, max_value=180.0)
        f1_alt = st.number_input("Altitude 1 (m)", value=10668, min_value=0)
        f1_speed = st.number_input("Speed 1 (m/s)", value=250.0, min_value=0.0)
        f1_heading = st.number_input("Heading 1 (deg)", value=180.0, min_value=0.0, max_value=360.0)

    with col2:
        st.subheader("Flight 2")
        f2_id = st.text_input("Flight ID 2", value="UA456")
        f2_lat = st.number_input("Latitude 2", value=40.7200, min_value=-90.0, max_value=90.0)
        f2_lon = st.number_input("Longitude 2", value=-74.0100, min_value=-180.0, max_value=180.0)
        f2_alt = st.number_input("Altitude 2 (m)", value=10700, min_value=0)
        f2_speed = st.number_input("Speed 2 (m/s)", value=240.0, min_value=0.0)
        f2_heading = st.number_input("Heading 2 (deg)", value=270.0, min_value=0.0, max_value=360.0)

    if st.button("🔍 Predict Risk", use_container_width=True):
        timestamp = datetime.utcnow().isoformat() + "Z"

        payload = {
            "flight_1": {
                "flight_id": f1_id,
                "timestamp_iso": timestamp,
                "lat": f1_lat,
                "lon": f1_lon,
                "alt_m": int(f1_alt),
                "speed_m_s": f1_speed,
                "heading": f1_heading
            },
            "flight_2": {
                "flight_id": f2_id,
                "timestamp_iso": timestamp,
                "lat": f2_lat,
                "lon": f2_lon,
                "alt_m": int(f2_alt),
                "speed_m_s": f2_speed,
                "heading": f2_heading
            }
        }

        try:
            response = requests.post(f"{api_url}/predict", json=payload, timeout=10)
            if response.status_code == 200:
                result = response.json()

                st.success("✅ Prediction Complete")

                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric(
                        "Risk Probability",
                        f"{result['risk_probability']:.2%}",
                        delta=None
                    )

                with col2:
                    st.metric(
                        "Recommended Action",
                        result['recommended_action'],
                        delta=None
                    )

                with col3:
                    st.metric(
                        "Distance (km)",
                        f"{result['distance_km']:.2f}",
                        delta=None
                    )

                with col4:
                    st.metric(
                        "Altitude Diff (m)",
                        f"{result['altitude_diff_m']}",
                        delta=None
                    )

                # Risk visualization
                risk_level = result['risk_probability']
                if risk_level > 0.7:
                    st.error("🚨 CRITICAL RISK - Immediate action required!")
                elif risk_level > 0.4:
                    st.warning("⚠️ ELEVATED RISK - Monitor closely")
                else:
                    st.info("ℹ️ LOW RISK - Situation appears safe")

            else:
                st.error(f"API Error: {response.status_code}")
                st.json(response.json())

        except requests.exceptions.ConnectionError:
            st.error(f"❌ Cannot connect to API at {api_url}")
            st.info("Make sure the API is running: `docker-compose up` or `python -m uvicorn src.app.api:app`")
        except Exception as e:
            st.error(f"Error: {e}")


elif mode == "Batch Analysis":
    st.header("Batch Flight Analysis")

    uploaded_file = st.file_uploader("Upload CSV with flight pairs", type=["csv"])

    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        st.write(f"Loaded {len(df)} flight pairs")
        st.dataframe(df.head())

        if st.button("Analyze All Pairs"):
            progress_bar = st.progress(0)
            results = []

            for idx, row in df.iterrows():
                payload = {
                    "flight_1": {
                        "flight_id": str(row.get("f1_id", f"F1_{idx}")),
                        "timestamp_iso": datetime.utcnow().isoformat() + "Z",
                        "lat": float(row["f1_lat"]),
                        "lon": float(row["f1_lon"]),
                        "alt_m": int(row["f1_alt"]),
                        "speed_m_s": float(row["f1_speed"]),
                        "heading": float(row["f1_heading"])
                    },
                    "flight_2": {
                        "flight_id": str(row.get("f2_id", f"F2_{idx}")),
                        "timestamp_iso": datetime.utcnow().isoformat() + "Z",
                        "lat": float(row["f2_lat"]),
                        "lon": float(row["f2_lon"]),
                        "alt_m": int(row["f2_alt"]),
                        "speed_m_s": float(row["f2_speed"]),
                        "heading": float(row["f2_heading"])
                    }
                }

                try:
                    response = requests.post(f"{api_url}/predict", json=payload, timeout=10)
                    if response.status_code == 200:
                        result = response.json()
                        result["pair_index"] = idx
                        results.append(result)
                except Exception as e:
                    st.warning(f"Error processing pair {idx}: {e}")

                progress_bar.progress((idx + 1) / len(df))

            if results:
                results_df = pd.DataFrame(results)
                st.dataframe(results_df)

                # Show statistics
                col1, col2, col3 = st.columns(3)
                with col1:
                    high_risk = (results_df["risk_probability"] > 0.7).sum()
                    st.metric("High Risk Pairs", high_risk)
                with col2:
                    medium_risk = ((results_df["risk_probability"] > 0.4) & (results_df["risk_probability"] <= 0.7)).sum()
                    st.metric("Medium Risk Pairs", medium_risk)
                with col3:
                    low_risk = (results_df["risk_probability"] <= 0.4).sum()
                    st.metric("Low Risk Pairs", low_risk)


elif mode == "System Status":
    st.header("System Status")

    try:
        response = requests.get(f"{api_url}/health", timeout=5)
        if response.status_code == 200:
            health = response.json()

            col1, col2, col3 = st.columns(3)

            with col1:
                status_color = "🟢" if health["status"] == "healthy" else "🟡"
                st.metric("API Status", f"{status_color} {health['status']}")

            with col2:
                model_color = "🟢" if health["model_loaded"] else "🔴"
                st.metric("Model Status", f"{model_color} {'Loaded' if health['model_loaded'] else 'Not Loaded'}")

            with col3:
                db_color = "🟢" if health["database_healthy"] else "🔴"
                st.metric("Database Status", f"{db_color} {'Healthy' if health['database_healthy'] else 'Offline'}")

            st.success("System is operational!")
        else:
            st.error(f"Health check failed: {response.status_code}")

    except requests.exceptions.ConnectionError:
        st.error(f"❌ Cannot connect to API at {api_url}")
        st.info("Start the API with: `docker-compose up` or `python -m uvicorn src.app.api:app --reload`")
    except Exception as e:
        st.error(f"Error: {e}")

# Footer
st.markdown("---")
st.markdown("""
### About
Flight Safety Alert uses machine learning to predict potential close approaches between aircraft.
The system analyzes relative distance, altitude, speed, and heading to estimate collision risk.

**Features Analyzed:**
- Great-circle distance between aircraft
- Altitude differential
- Relative speed
- Heading difference
- Time-to-conflict estimation

For more information, see the [README](../README.md)
""")
