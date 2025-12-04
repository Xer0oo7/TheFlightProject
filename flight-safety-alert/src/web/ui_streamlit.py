"""Simple Streamlit ATC UI demonstrating pair scoring from sample data."""
import streamlit as st
import pandas as pd
import asyncio
from src.data.opensky_client import load_sample_csv
from src.app.ingest_worker import IngestWorker
from src.models.feature_builder import build_pair_features, vectorize_features
from src.app.inference import InferenceEngine

st.title("Flight Safety — ATC Demo")

st.markdown("Upload a sample CSV or use the built-in sample to compute candidate pairs and risk scores.")

use_sample = st.button("Use sample_data/sample_flights.csv")

if use_sample:
    # run a single ingest iteration and show top pairs
    worker = IngestWorker()
    pairs = asyncio.run(worker.run_once())
    st.write(f"Found {len(pairs)} candidate pairs")

    # build enriched map by reusing worker enrich (quick approach)
    # For demo, reload sample and create enriched mapping
    enriched_map = {}
    for s in load_sample_csv("sample_data/sample_flights.csv"):
        enriched = asyncio.run(worker.enrich_state(s))
        sid = s.icao24 + ":" + (s.callsign or "") + ":" + str(s.time_position or "")
        enriched_map[sid] = enriched

    rows = []
    for a, b in pairs:
        f = build_pair_features((a, b), enriched_map)
        rows.append(f)

    if rows:
        X = vectorize_features(rows)
        scores = InferenceEngine.predict_batch(rows)
        df = pd.DataFrame(rows)
        df["score"] = scores
        df = df.sort_values("score", ascending=False)
        st.dataframe(df.head(50))
    else:
        st.info("No candidate pairs generated from sample.")

else:
    st.info("Click 'Use sample_data/sample_flights.csv' to run the demo.")
